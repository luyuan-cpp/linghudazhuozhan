"""Offline tests only. Neither Codex nor an image endpoint is invoked."""
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import json
import subprocess
import tempfile

import invoke_image_api as policy


class ImagePolicy(TestCase):
    def test_no_agent_text_or_requested_value_as_evidence(self):
        event = dict(type="item.completed", item=dict(type="image_generation", status="completed",
                                                     quality="max", model=policy.MODEL))
        self.assertTrue(policy.confirmed_event(json.dumps(event)))
        event["item"]["type"] = "agent_message"
        self.assertFalse(policy.confirmed_event(json.dumps(event)))
        event["item"]["type"] = "image_generation"
        event["item"]["quality"] = "high"
        self.assertFalse(policy.confirmed_event(json.dumps(event)))

    def test_readonly_alpha_and_dimension_check(self):
        master = policy.ROOT / "art/commercial-1to1/masters/feature_modal_master_approved.png"
        policy.require_clip(master, "1680x944", "transparent")
        with self.assertRaises(ValueError):
            policy.require_clip(master, "1080x1920", "transparent")
        with self.assertRaises(ValueError):
            policy.require_clip(master, "1680x944", "opaque")

    def test_cli_unconfirmed_stops_without_output(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(policy,"ROOT",Path(tmp).resolve()), \
             patch.object(policy,"resolve_codex_exe",return_value="mock"), \
             patch.object(policy.subprocess,"run") as run, \
             patch.dict(policy.os.environ,{"OPENAI_API_KEY":"ignored","CODEX_API_KEY":"ignored"}):
            run.side_effect = [subprocess.CompletedProcess([],0,"Logged in using ChatGPT",""),
                               subprocess.CompletedProcess([],0,"{}","")]
            out = Path(tmp)/"candidate.png"
            args = type("Options", (), dict(output=out, reference=[], size="1080x1920",
                                           background="opaque",timeout=1))
            with self.assertRaisesRegex(ValueError,"no confirmed"):
                policy.generate(args,"test fixture")
            self.assertFalse(list(Path(tmp).iterdir()))
            for call in run.call_args_list:
                self.assertNotIn("OPENAI_API_KEY",call.kwargs["env"])
                self.assertNotIn("CODEX_API_KEY",call.kwargs["env"])
