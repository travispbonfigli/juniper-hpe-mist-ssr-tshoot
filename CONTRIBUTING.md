# Contributing

Thanks for helping improve the Juniper Mist SSR Troubleshooting Toolkit. The toolkit is used by NOC engineers on
live networks, so every change has to keep it predictable and safe.

## The rules

1. **Read-only, always.** The toolkit only sends HTTPS `GET` requests, and only through `MistClient.get()`. A change
   that needs `POST`, `PUT`, `PATCH` or `DELETE`, or another way to reach the network, will not be accepted. A test
   enforces this.
2. **Credentials stay out of everything.** The API token comes from `MIST_API_TOKEN` or the hidden prompt. It is
   never printed, logged, exported or stored. Secret-looking site variables stay masked.
3. **No guessing.** Missing or unexpected data is shown as `UNKNOWN` or `-`, never filled in.
4. **Python 3.6 to 3.13.** No f-strings, walrus operator or other 3.7+ features. CI runs every supported version.
5. **One file, one dependency.** The toolkit stays a single script that needs only `requests`.
6. **Stable output.** Options 1 to 3 must print byte-identical output to the previous release unless a change is
   agreed first. Script lines stay at 100 characters or fewer.
7. **No real data.** Tests, examples and sample output use the fictional organization in `tests/mockmist.py`. Never
   commit tokens, organization IDs, real site names, IP addresses, MACs or serials.

## Making a change

1. Pick an item from [ROADMAP.md](ROADMAP.md) or open an issue first for anything new.
2. Make the change with tests against the mocked Mist API in `tests/`.
3. Run the suite (no network or Mist account needed):

   ```bash
   python3 tests/test_toolkit.py template_ops_mist_ssr_tshoot_v3.0.py
   ```

   To confirm options 1 to 3 are unchanged, pass the previous release's script as a second argument.
4. If a report's output changed on purpose, regenerate the published examples:

   ```bash
   UPDATE_SAMPLES=1 python3 tests/test_toolkit.py template_ops_mist_ssr_tshoot_v3.0.py
   ```

5. Add a line under `## [Unreleased]` in [CHANGELOG.md](CHANGELOG.md) and in the changelog at the top of the
   script, and update the README if the behavior an operator sees has changed.

## Reporting problems

Use the issue templates for bugs and ideas, and redact real names and addresses from any output you paste.
Security problems go through [SECURITY.md](SECURITY.md), never a public issue.
