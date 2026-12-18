"""Checks that the workbench exposes connection metadata only."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
from openai_connection import OpenAIConnection, RECOMMENDED_MODELS


class OpenAIConnectionTest(unittest.TestCase):
    def test_stores_only_public_verified_model_metadata(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            connection = OpenAIConnection(root)
            connection.helper = Path(__file__)
            with patch("openai_connection.subprocess.run") as run:
                supported_models = sorted({model for _, model, _ in RECOMMENDED_MODELS})
                run.return_value.stdout = json.dumps({
                    "status": "verified", "models": [*supported_models, "irrelevant-model"],
                    "key": "unexpected private information",
                }).encode()
                result = connection.perform("check")
                request_args = run.call_args.args[0]
                self.assertEqual(request_args, [str(connection.helper), "check"])
                self.assertEqual(result, {"status": "verified", "models": supported_models})
                self.assertNotIn("private", connection.state_path.read_text())
                run.return_value.stdout = b'{"status":"saved"}'
                self.assertTrue(all(model["listed"] for model in connection.state()["recommendedModels"]))

    def test_provider_failure_returns_a_local_message_and_safe_status(self):
        with TemporaryDirectory() as directory:
            connection = OpenAIConnection(directory)
            connection.helper = Path(__file__)
            with patch("openai_connection.subprocess.run") as run:
                run.return_value.stdout = b'{"status":"api_error","httpStatus":401,"message":"buffer from server"}'
                result = connection.perform("check")
                self.assertEqual(result["httpStatus"], 401)
                self.assertNotIn("buffer from server", json.dumps(result))

    def test_cancel_preserves_last_check(self):
        with TemporaryDirectory() as directory:
            connection = OpenAIConnection(directory)
            state = {"status": "verified", "models": ["gpt-5.6-terra"]}
            connection.save_state(state)
            with patch.object(connection, "call_helper", return_value={"status": "cancelled"}):
                connection.perform("configure")
            self.assertEqual(json.loads(connection.state_path.read_text()), state)


if __name__ == "__main__":
    unittest.main()
