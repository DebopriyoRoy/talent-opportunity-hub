from selenium.webdriver.common.by import By
from test_cases_UI.setup_testcases import BaseTestcases
import time

class LoginTests(BaseTestcases):    

    def test_login_user(self):
        self.driver.get(self.live_server_url)
        login_progress_button = self.driver.find_element(By.ID, 'login_button')
        self.driver.execute_script("arguments[0].click();", login_progress_button)
        username_input = self.driver.find_element(By.ID, 'id_username')
        password_input = self.driver.find_element(By.ID, 'id_password')
        login_button = self.driver.find_element(By.ID, 'login_button')
        username_input.send_keys(self.username_cred)
        password_input.send_keys(self.password_cred)
        self.driver.execute_script("arguments[0].click();", login_button)