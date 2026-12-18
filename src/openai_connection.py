"""Local settings for the school-project Keychain helper."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile
from threading import Lock

RECOMMENDED_MODELS = (
    ("Stage 2", "gpt-6.2-sol", "medium"),
    ("Stage 3", "gpt-6.2-astra", "high"),
    ("Semantic verification", "gpt-6.2-astra", "high"),
)
MODEL_IDS = {model for _, model, _ in RECOMMENDED_MODELS}
STATUSES = {"missing", "saved", "cancelled", "verified", "keychain_error", "network_error", "api_error", "invalid_input"}


class OpenAIConnection:
    def __init__(self, data_dir):
        self.helper = Path(__file__).resolve().parent.parent / ".local-data/openai-connection"
        self.state_path = Path(data_dir) / "openai-connection-state.json"
        self.action_lock = Lock()

    def call_helper(self, command):
        if not self.helper.is_file():
            return {"status": "unavailable", "message": "The macOS Keychain helper has not been built."}
        try:
            result = subprocess.run([str(self.helper), command], stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                    timeout=None if command == "configure" else 30)
            payload = json.loads(result.stdout)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            return {"status": "helper_error", "message": "The Keychain helper did not respond."}
        status = payload.get("status") if isinstance(payload, dict) else None
        if not isinstance(status, str) or status not in STATUSES:
            return {"status": "helper_error", "message": "The Keychain helper returned an unexpected result."}
        public = {"status": status}
        if status == "verified":
            models = payload.get("models", [])
            if not isinstance(models, list) or any(not isinstance(model, str) for model in models):
                return {"status": "helper_error", "message": "The model list could not be read."}
            public["models"] = sorted(MODEL_IDS.intersection(models))
        if status in {"keychain_error", "network_error", "api_error", "invalid_input"}:
            # Never relay raw helper output or a provider response to the browser.
            public["message"] = {
                "keychain_error": "macOS Keychain is unavailable or denied access.",
                "network_error": "Could not reach the OpenAI API.",
                "api_error": "The OpenAI API did not return a model list. Check the key’s Models read permission.",
                "invalid_input": "Enter an existing school project API key in the native dialog.",
            }[status]
            http_status = payload.get("httpStatus")
            if type(http_status) is int and 400 <= http_status <= 599:
                public["httpStatus"] = http_status
        return public

    def state(self):
        presence = self.call_helper("status")
        last = {}
        if presence["status"] == "saved":
            try:
                last = json.loads(self.state_path.read_text())
            except (FileNotFoundError, ValueError):
                pass
        reported = set(last.get("models", [])) if last.get("status") == "verified" else set()
        return {
            "connection": presence, "lastCheck": last,
            "recommendedModels": [
                {"stage": stage, "model": model, "reasoningEffort": effort,
                 "listed": model in reported}
                for stage, model, effort in RECOMMENDED_MODELS
            ],
        }

    def perform(self, command):
        if command not in {"configure", "check"}:
            raise ValueError("Unknown connection action.")
        if not self.action_lock.acquire(blocking=False):
            return {"status": "busy", "message": "The native configuration or connection check is already open."}
        try:
            result = self.call_helper(command)
            if result["status"] not in {"cancelled", "invalid_input"}:
                self.save_state({**result, "checkedAt": datetime.now(timezone.utc).isoformat()})
            return result
        finally:
            self.action_lock.release()

    def save_state(self, state):
        with NamedTemporaryFile(mode="w", dir=self.state_path.parent, delete=False) as stream:
            temporary = Path(stream.name)
        try:
            temporary.write_text(json.dumps(state, indent=2) + "\n")
            os.replace(temporary, self.state_path)
        finally:
            temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["status", "configure", "check"])
    args = parser.parse_args()
    connection = OpenAIConnection(Path(__file__).resolve().parent.parent / ".local-data")
    print(json.dumps(connection.state() if args.action == "status" else connection.perform(args.action)))
