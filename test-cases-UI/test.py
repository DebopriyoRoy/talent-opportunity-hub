import os
import json
import time
import shutil
from selenium import webdriver
from django.urls import reverse
from django.conf import settings
from django.utils.html import escape
from django.test import LiveServerTestCase
from django.contrib.admin.sites import site
from selenium.webdriver.common.by import By
from django.contrib.auth import get_user_model
from django.core.management import call_command
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support import expected_conditions as EC

# from login_UI_testcases import run_test_login
# from register_UI_testcase import run_test_register

User = get_user_model()

class MySeleniumTests(LiveServerTestCase):

    # This is the method that will setup the test enviroment with all the nessesary information #
    # ie. fixtures, superuser, and test enviroment #
    def setUp(self, headless=False):
        # PLACE HOLDER | NEED TO FIND OUT MORE INFO ON TEST CASES #
        self.username_cred = 'admin'
        self.password_cred = '123'
        self.fail_count = 0

        # ASK ABOUT FIXTURES # 
        # NEED FIXTURES FOR DATA LOADING #
        # PERHAPS DUMP DATABASE INTO .YAML FILE FOR TEST CASE #
        # NEED A ./loaddata.sh FILE FOR THE PROJECT #

        User.objects.create_superuser(username=self.username_cred, password=self.password_cred)
        call_command('collectstatic', verbosity=0, interactive=False)
        chrome_options = Options()
        if headless:
            chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        os.environ["PATH"] += os.pathsep + 'fixtures/chromedriver' #TODO# FIXTURE PATH NEEDS TWEAKING #
        self.driver = webdriver.Chrome(options=chrome_options)
        super().setUp()

    # This is the method that will report any failures and tear down the active testcase enviroment #
    def tearDown(self, teardown=True):
        print(f"Total dailed Tests: {self.fail_count}")
        self.driver.quit()
        outcome = self._outcome
        result = getattr(outcome, 'result', None)
        if result:
            failed_tests = [test for test, exc_info in result.errors + result.failures if exc_info]
        else:
            failed_tests = []
        if failed_tests:
            self.__class__.fail_count += 1
        if teardown:
            call_command('flush', verbosity=0, interactive=False, database='default')
            staticfiles_dir = os.path.join(settings.BASE_DIR, 'staticfiles')
            if os.path.exists(staticfiles_dir):
                shutil.rmtree(staticfiles_dir)
        super().tearDown()

    #quick and repeatable method to login a new user without needing to insert this code everytime | requires 2 args, username&password
    def login_user(self, username_cred, password_cred):
        login_progress_button = self.driver.find_element(By.CSS_SELECTOR, '.btn.btn-outline-primary.me-2')
        login_progress_button.click()
        username_input = self.driver.find_element(By.ID, 'id_username')
        password_input = self.driver.find_element(By.ID, 'id_password')
        login_button = self.driver.find_element(By.CSS_SELECTOR, '.btn.btn-primary.horizonal-align-right')
        username_input.send_keys(username_cred)
        password_input.send_keys(password_cred)
        login_button.click()

    def test_cases_gui(self):
        self.driver.get(self.live_server_url) #MIGHT NEED TO CHANGE WITH ADDED URL PREFEXTURE #
        time.sleep(100)
        self.login_user('admin', '123')
        # run_test_login(self)
        # run_test_register(self)

    