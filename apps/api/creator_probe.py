"""Private spot checks. No database, persistent credentials, uploads or public HTTP routes."""
import argparse
import json
import os
import sys

import requests

from heatwave.facebook_probe import read_facebook
from heatwave.instagram_probe import read_instagram
from heatwave.probe_http import ProbeError
from heatwave.tiktok_probe import read_tiktok


def _required(name):
    value = os.getenv(name, "").strip()
    if not value:
        raise ProbeError("missing_" + name)
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="source", required=True)
    ig = subs.add_parser("instagram", help="Eligible professional profile via Facebook Login")
    ig.add_argument("username")
    ig.add_argument("--expected-id", help="Require the target's previously verified account ID")
    subs.add_parser("facebook", help="Authorized Facebook Page")
    subs.add_parser("tiktok", help="Authorized TikTok user")
    args = parser.parse_args(argv)
    try:
        with requests.Session() as http:
            if args.source == "instagram":
                result = read_instagram(http, _required("INSTAGRAM_GRAPH_ACCESS_TOKEN"),
                                        _required("INSTAGRAM_BUSINESS_ACCOUNT_ID"), args.username, args.expected_id)
            elif args.source == "facebook":
                result = read_facebook(http, _required("FACEBOOK_PAGE_TOKEN"), _required("FACEBOOK_PAGE_ID"))
            else:
                result = read_tiktok(http, _required("TIKTOK_ACCESS_TOKEN"), _required("TIKTOK_OPEN_ID"))
    except ProbeError as exc:
        print(json.dumps({"platform": args.source, "error": str(exc)}), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
