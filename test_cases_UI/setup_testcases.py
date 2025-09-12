import os
import shutil

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import LiveServerTestCase
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

User = get_user_model()

# USE COMMAND 'uv run python manage.py test test_cases_UI' TO RUN THE TEST CASES #


class BaseTestcases(LiveServerTestCase):
    # This is the method that will setup the test enviroment with all the nessesary information #
    # ie. fixtures, superuser, and test enviroment #
    def setUp(self, headless=True):
        # PLACE HOLDER | NEED TO FIND OUT MORE INFO ON TEST CASES #
        self.username_cred = "admin"
        self.password_cred = "123"
        self.fail_count = 0

        # ASK ABOUT FIXTURES #
        # NEED FIXTURES FOR DATA LOADING #
        # PERHAPS DUMP DATABASE INTO .YAML FILE FOR TEST CASE #
        # NEED A ./loaddata.sh FILE FOR THE PROJECT #

        User.objects.create_superuser(
            username=self.username_cred, password=self.password_cred
        )
        # call_command("collectstatic", verbosity=0, interactive=False)
        chrome_options = Options()
        if headless:
            chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        os.environ["PATH"] += (
            os.pathsep + "fixtures/chromedriver"
        )  # TODO# FIXTURE PATH NEEDS TWEAKING #
        self.driver = webdriver.Chrome(options=chrome_options)
        super().setUp()

    # This is the method that will report any failures and tear down the active testcase enviroment #
    def tearDown(self, teardown=True):
        print(f"Total dailed Tests: {self.fail_count}")
        self.driver.quit()
        # outcome = self._outcome
        # result = getattr(outcome, 'result', None)
        # if result:
        #     failed_tests = [test for test, exc_info in result.errors + result.failures if exc_info]
        # else:
        #     failed_tests = []
        # if failed_tests:
        #     self.__class__.fail_count += 1
        if teardown:
            call_command("flush", verbosity=0, interactive=False, database="default")
            staticfiles_dir = os.path.join(settings.BASE_DIR, "staticfiles")
            if os.path.exists(staticfiles_dir):
                shutil.rmtree(staticfiles_dir)
        super().tearDownClass()
