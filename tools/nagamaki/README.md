# 長巻モードの作り方

長巻式 v2.4（Karabiner の設定）を、Cornix の keymap に移すための道具。

1. `extract_nagamaki.py <karabiner.json> nagamaki_rules.json`：Karabiner の長巻式の決まりを JSON に取り出す
2. `gen_nagamaki.py nagamaki_rules.json ../../config/cornix.keymap`：keymap の `NAGAMAKI-...` の印の間を作り直す

長巻モードの出入りでは F18（入る）・F19（抜ける）を送る。Karabiner 側でこれを受けて、F18 で「通常ローマ字」、F19 で「AZIK」のプロファイルに切り替える（dotfiles の karabiner.json）。
