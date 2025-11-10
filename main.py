import os
import requests
from dotenv import load_dotenv
from terminaltables import AsciiTable

HH_AREA_MOSCOW = 1
HH_PERIOD_30_DAYS = 30
HH_PAGE_SIZE = 100

SJ_TOWN_MOSCOW = 4
SJ_CATALOGUE_IT = 48
SJ_PERIOD_30_DAYS = 30
SJ_PAGE_SIZE = 100

SALARY_FROM_COEFFICIENT = 1.2
SALARY_TO_COEFFICIENT = 0.8


def predict_rub_salary(salary_from, salary_to):
    '''Рассчитывает среднюю зарплату'''
    if salary_from and salary_to:
        return (salary_from + salary_to) / 2
    elif salary_from:
        return int(salary_from * SALARY_FROM_COEFFICIENT)
    else:
        return int(salary_to * SALARY_TO_COEFFICIENT)


def get_hh_vacancies(language):
    '''Вакансии с HeadHunter'''
    url = "https://api.hh.ru/vacancies"
    params = {
        "text": f"Программист {language}",
        "area": HH_AREA_MOSCOW,
        "period": HH_PERIOD_30_DAYS,
        "per_page": HH_PAGE_SIZE
    }

    vacancies = []
    page = 0
    vacancies_found = 0

    while True:
        params["page"] = page
        response = requests.get(url, params=params)
        response.raise_for_status()
        hh_responce = response.json()

        vacancies.extend(hh_responce.get("items", []))

        if page == 0:
            vacancies_found = hh_responce.get("found", 0)

        if not hh_responce.get("pages") or page >= hh_responce["pages"]:
            break

        page += 1

    return vacancies, vacancies_found


def predict_rub_salaries_hh(vacancies):
    '''Ожидаемая зп с HeadHunter'''
    salaries = []

    for vacancy in vacancies:
        salary = vacancy.get("salary")
        if not salary or salary.get("currency") != "RUR":
            continue

        salary_from = salary.get("from")
        salary_to = salary.get("to")

        if not salary_from and not salary_to:
            continue

        predicted_salary = predict_rub_salary(salary_from, salary_to)
        if predicted_salary:
            salaries.append(predicted_salary)

    return salaries


def get_salary_stats_hh(languages):
    '''Статистика по HeadHunter'''
    stats = {}

    for language in languages:
        vacancies, vacancies_found = get_hh_vacancies(language)
        salaries = predict_rub_salaries_hh(vacancies)

        stats[language] = {
            "vacancies_found": vacancies_found,
            "vacancies_processed": len(salaries),
            "average_salary": int(sum(salaries)/len(salaries)) if salaries else None
        }

    return stats


def get_sj_vacancies(language, superjob_secret_key):
    '''Вакансии с SuperJob'''
    url = "https://api.superjob.ru/2.0/vacancies"
    headers = {"X-Api-App-Id": superjob_secret_key}

    params = {
        "town": SJ_TOWN_MOSCOW,
        "catalogues": SJ_CATALOGUE_IT,
        "period": SJ_PERIOD_30_DAYS,
        "keyword": language,
        "count": SJ_PAGE_SIZE
    }

    vacancies = []
    page = 0
    more = True
    vacancies_found = 0

    while more:
        params["page"] = page
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        sj_responce = response.json()

        vacancies.extend(sj_responce.get("objects", []))

        if page == 0:
            vacancies_found = sj_responce.get("total", 0)

        more = sj_responce.get("more", False)
        page += 1

    return vacancies, vacancies_found


def predict_rub_salaries_sj(vacancies):
    '''Ожидаемая зп с SuperJob'''
    salaries = []

    for vacancy in vacancies:
        currency = vacancy.get("currency")
        salary_from = vacancy.get("payment_from")
        salary_to = vacancy.get("payment_to")

        if currency != "rub" or (not salary_from and not salary_to):
            continue

        predicted_salary = predict_rub_salary(salary_from, salary_to)
        if predicted_salary:
            salaries.append(predicted_salary)

    return salaries


def get_salary_stats_sj(languages, superjob_secret_key):
    '''Статистика по SuperJob'''
    stats = {}

    for language in languages:
        vacancies, vacancies_found = get_sj_vacancies(language, superjob_secret_key)
        salaries = predict_rub_salaries_sj(vacancies)

        stats[language] = {
            "vacancies_found": vacancies_found,
            "vacancies_processed": len(salaries),
            "average_salary": int(sum(salaries)/len(salaries)) if salaries else None
        }

    return stats


def create_table(stats, title):
    '''Создает таблицу'''
    rows = [
        (
            "Язык программирования",
            "Вакансий найдено",
            "Вакансий обработано",
            "Средняя зарплата"
        )
    ]

    for language, stat in stats.items():
        rows.append(
            (
                language,
                stat["vacancies_found"],
                stat["vacancies_processed"],
                stat["average_salary"]
            )
        )

    table = AsciiTable(rows, title)
    return table.table


def main():
    load_dotenv()
    superjob_key = os.environ["SUPERJOB_API_KEY"]

    languages = [
        "GO", "C", "C#", "C++", "PHP", "Ruby",
        "Python", "Java", "JavaScript", "Kotlin"
    ]

    hh_stats = get_salary_stats_hh(languages)
    sj_stats = get_salary_stats_sj(languages, superjob_key)

    print(create_table(hh_stats, "HeadHunter Moscow"))
    print(create_table(sj_stats, "SuperJob Moscow"))


if __name__ == "__main__":
    main()
