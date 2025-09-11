# import requests
# from selenium.webdriver.common.by import By

# from test_cases_UI.setup_testcases import BaseTestcases

# # Make sure mailhog is on | podman run -d -p 1025:1025 -p 8025:8025 --name mailhog docker.io/mailhog/mailhog
# # To turn it off | podman rm -f mailhog
# # To check podman containers active | podman ps


# def check_mailhog_for_email(to_address, mailhog_host="http://localhost:8025"):
#     url = f"{mailhog_host}/api/v1/messages?recipient={to_address}"
#     response = requests.get(url)
#     response.raise_for_status()
#     messages = response.json()
#     return messages


# class RegisterTests(BaseTestcases):
#     def test_email_sending(self):
#         self.driver.get(self.live_server_url)
#         register_progress_button = self.driver.find_element(By.ID, "register_button")
#         self.driver.execute_script("arguments[0].click();", register_progress_button)
#         email_input = self.driver.find_element(By.ID, "id_email")
#         password1_input = self.driver.find_element(By.ID, "id_password1")
#         password2_input = self.driver.find_element(By.ID, "id_password2")
#         register_button = self.driver.find_element(By.ID, "register_button")
#         agree_button = self.driver.find_element(By.ID, "id_agree_terms")
#         email_input.send_keys("test@mun.ca")
#         password1_input.send_keys("Testpassword12")
#         password2_input.send_keys("Testpassword12")
#         self.driver.execute_script("arguments[0].click();", agree_button)
#         self.driver.execute_script("arguments[0].click();", register_button)
#         messages = check_mailhog_for_email(
#             "test@mun.ca", mailhog_host="http://localhost:8025"
#         )
#         if len(messages) > 0:
#             print("email was sent")
