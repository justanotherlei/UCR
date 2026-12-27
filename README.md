# UCR 0.3.1

Six local policy groups use 16 ordered classical rule sets. Keep filenames stable. No node credentials belong here.

The daily job checks MetaCubeX (OpenAI, Anthropic, Google DeepMind, xAI) and Sukka AIGC. Only exact agreement on DOMAIN or DOMAIN-SUFFIX can add entries to ucr04.yaml. Keyword rules are excluded. The original entries stay manual. Other sets are checked for overlap and left intact. Managed entries expire only after both sources drop them for at least seven days of elapsed time between observations. Source failures, unexpected volume and failed routing tests stop the update. See Actions summaries for diffs, and changes.md for published changes.

Run python maintain.py for a preview or python maintain.py --test for offline checks. The scheduled workflow runs at 04:17 China time. To roll back, pause the workflow and revert the update commit including tracking.json. Keep static profiles locally for outages.

Sources and license notices
- https://github.com/MetaCubeX/meta-rules-dat
- https://github.com/v2fly/domain-list-community
- https://github.com/SukkaLab/ruleset.skk.moe (Sukka, AGPL-3.0)
- https://github.com/SukkaW/Surge

