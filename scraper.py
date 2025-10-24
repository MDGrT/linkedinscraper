from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import pandas as pd
from sqlalchemy import create_engine
import maskpass


def main():
    options = webdriver.ChromeOptions()
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    username = input("Email: ")
    pass_word = maskpass.askpass()
    job_query = input("Enter Job Query: ")

    driver = webdriver.Chrome(options=options)
    driver.get("https://www.linkedin.com/login")
    wait = WebDriverWait(driver, 15)

    email = wait.until(EC.presence_of_element_located((By.ID, "username")))
    password = wait.until(EC.presence_of_element_located((By.ID, "password")))
    email.send_keys(username)
    password.send_keys(pass_word, Keys.ENTER)

    search = wait.until(
        EC.presence_of_element_located((By.XPATH, "//input[@aria-label='Search']"))
    )
    search.send_keys(job_query + Keys.ENTER)
    time.sleep(2)

    search_all_jobs = wait.until(
        EC.element_to_be_clickable(
            (By.LINK_TEXT, "See all job results in United States")
        )
    )
    search_all_jobs.click()

    jobs = scroll_jobs(driver, wait)
    
    driver.quit()

    write_to_database(jobs)


def scrape_jobs(driver):
    results = driver.find_elements(By.XPATH, "//main//ul/li")

    data = []

    for result in results:
        try:
            title_elem = result.find_element(
                By.CSS_SELECTOR, "a.job-card-container__link strong"
            )
            title = title_elem.text.strip()
            link = title_elem.get_attribute("href")
            company_name = result.find_element(
                By.CSS_SELECTOR, ".artdeco-entity-lockup__subtitle span"
            ).text.strip()
            location = result.find_element(
                By.CSS_SELECTOR, ".job-card-container__metadata-wrapper li span"
            ).text.strip()
            try:
                salary = result.find_elements(
                    By.CSS_SELECTOR, ".artdeco-entity-lockup__metadata ul li span"
                )[0].text.strip()
            except:
                salary = "Not specified"
        except Exception:
            continue

        data.append(
            {
                "Job Title": title,
                "Company Name": company_name,
                "Location": location,
                "Link": link,
                "Salary": salary,
            }
        )

    return data


def scroll_jobs(driver, wait):
    all_jobs = []
    while True:
        jobs_list = wait.until(EC.presence_of_element_located((By.TAG_NAME, "ul")))
        driver.execute_script(
            "arguments[0].scrollTop = arguments[0].scrollHeight", jobs_list
        )
        time.sleep(2)

        all_jobs.extend(scrape_jobs(driver))

        try:
            next_button = wait.until(
                EC.element_to_be_clickable(
                    (By.XPATH, "//button[contains(@aria-label, 'View next page')]")
                )
            )
            driver.execute_script("arguments[0].scrollIntoView();", next_button)
            next_button.click()
            time.sleep(3)
        except:
            print("No more pages!!")
            break
    return all_jobs


def write_to_database(data):
    jobs_df = pd.DataFrame(data)
    jobs_df.to_csv("linkedin_jobs.csv", index=False)
    
    engine = create_engine("postgresql+psycopg2://postgres:omobonso@localhost:5432/postgres")
    jobs_df.to_sql("linkedin_jobs", engine, if_exists="append", index=False)

    print("Data Inserted Successfully!")


if __name__ == "__main__":
    main()
