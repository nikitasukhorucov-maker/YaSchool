import re
import shutil
import subprocess
import unittest

import app


class FrontendScriptTests(unittest.TestCase):
    def test_embedded_javascript_has_valid_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is not installed in this environment")

        with open(app.__file__, encoding="utf-8") as source:
            page = re.search(r'PAGE = r"""(.*?)"""', source.read(), re.DOTALL)
        self.assertIsNotNone(page, "The HTML page template was not found")

        script = re.search(r"<script>(.*?)</script>", page.group(1), re.DOTALL)
        self.assertIsNotNone(script, "The page JavaScript block was not found")

        result = subprocess.run(
            [node, "--check"],
            input=script.group(1),
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(
            result.returncode,
            0,
            msg=result.stderr or result.stdout or "JavaScript syntax validation failed",
        )


if __name__ == "__main__":
    unittest.main()
