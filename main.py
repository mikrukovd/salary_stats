import os
import requests
from dotenv import load_dotenv
from terminaltables import AsciiTable


def predict_rub_salary(salary_from, salary_to):
    '''Рассчитывает среднюю зарплату'''
    if salary_from and salary_to:
        return (salary_from + salary_to) / 2
    elif salary_from:
        return int(salary_from * 1.2)
    else:
        return int(salary_to * 0.8)


def get_hh_vacancies(language):
    '''Вакансии с HeadHunter'''
    url = "https://api.hh.ru/vacancies"
    params = {
        "text": f"Программист {language}",
        "area": 1,
        "period": 30,
        "per_page": 100
    }

    vacancies = []
    page = 0

    while True:
        params["page"] = page
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()

        vacancies.extend(data.get("items", []))

        if not data.get("pages") or page >= data["pages"]:
            break

        page += 1

    return vacancies


def predict_rub_salary_hh(vacancies):
    '''Ожидаемая зп с HeadHunter'''
    valid_salaries = []

    for vacancy in vacancies:
        salary = vacancy.get("salary")
        if not salary or salary.get("currency") != "RUR":
            continue

        salary_from = salary.get("from")
        salary_to = salary.get("to")

        if not salary_from and not salary_to:
            continue

        calculated_salary = predict_rub_salary(salary_from, salary_to)
        if calculated_salary:
            valid_salaries.append(calculated_salary)

    return valid_salaries


def get_salary_stats_hh(languages):
    '''Статистика по HeadHunter'''
    stats = {}

    for language in languages:
        vacancies = get_hh_vacancies(language)
        salaries = predict_rub_salary_hh(vacancies)

        stats[language] = {
            "vacancies_found": len(vacancies),
            "vacancies_processed": len(salaries),
            "average_salary": int(sum(salaries)/len(salaries)) if salaries else None
        }

    return stats


def get_sj_vacancies(language, superjob_secret_key):
    '''Вакансии с SuperJob'''
    url = "https://api.superjob.ru/2.0/vacancies"
    headers = {"X-Api-App-Id": superjob_secret_key}

    params = {
        "town": 4,
        "catalogues": 48,
        "period": 30,
        "keyword": language,
        "count": 100
    }

    vacancies = []
    page = 0
    has_more = True

    while has_more:
        params["page"] = page
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()

        vacancies.extend(data.get("objects", []))
        has_more = data.get("more", False)
        page += 1

    return vacancies


def predict_rub_salary_sj(vacancies):
    '''Ожидаемая зп с SuperJob'''
    valid_salaries = []

    for vacancy in vacancies:
        currency = vacancy.get("currency")
        salary_from = vacancy.get("payment_from")
        salary_to = vacancy.get("payment_to")

        if currency != "rub" or (not salary_from and not salary_to):
            continue

        calculated_salary = predict_rub_salary(salary_from, salary_to)
        if calculated_salary:
            valid_salaries.append(calculated_salary)

    return valid_salaries


def get_salary_stats_sj(languages, superjob_secret_key):
    '''Статистика по SuperJob'''
    stats = {}

    for language in languages:
        vacancies = get_sj_vacancies(language, superjob_secret_key)
        salaries = predict_rub_salary_sj(vacancies)

        stats[language] = {
            "vacancies_found": len(vacancies),
            "vacancies_processed": len(salaries),
            "average_salary": int(sum(salaries)/len(salaries)) if salaries else None
        }

    return stats


def create_table(job_statistics, title):
    '''Создает таблицу'''
    table_data = [
        (
            "Язык программирования",
            "Вакансий найдено",
            "Вакансий обработано",
            "Средняя зарплата"
        )
    ]

    for language, statistics in job_statistics.items():
        table_data.append(
            (
                language,
                statistics["vacancies_found"],
                statistics["vacancies_processed"],
                statistics["average_salary"]
            )
        )

    table_instance = AsciiTable(table_data, title)
    return table_instance.table


def main():
    load_dotenv()
    superjob_secret_key = os.environ["SUPERJOB_API_KEY"]

    programming_languages = [
        "GO", "C", "C#", "C++", "PHP", "Ruby",
        "Python", "Java", "JavaScript", "Kotlin"
    ]

    hh_statistics = get_salary_stats_hh(programming_languages)
    sj_statistics = get_salary_stats_sj(programming_languages, superjob_secret_key)

    hh_title = "HeadHunter Moscow"
    print(create_table(hh_statistics, hh_title))

    sj_title = "SuperJob Moscow"
    print(create_table(sj_statistics, sj_title))


if __name__ == "__main__":
    main()
