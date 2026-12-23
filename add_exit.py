# -*- coding: utf-8 -*-
"""統計ページに「第一技研の工事のご案内」を差し込む。何度流しても1つだけ（2026-12-23）。

    py add_exit.py            # 入れる（入っているページは作り直す）
    py add_exit.py --check    # 入っていない・古いページの数だけ出す（書き換えない）
    py add_exit.py --remove   # 全部外す（元に戻す）

--- なぜ入れるのか -------------------------------------------------------
検索から来る人の約8割が統計ページに着くのに、工事のページ（/gaisou/ など）への
道が無かった。1行の案内を「要点」（無ければ数字の欄）の下に、枠を最初の図の後に置く。

--- 守ること -------------------------------------------------------------
・統計ページは「当社の分析・見解は含まない」と書いている。案内は必ず
  「当社のご案内・公表統計ではありません」と区切る（文言を消さない）。
・代表電話を載せない。実績や約束の文を作文しない。写真は会社サイトの /photo/ の公開済みだけ。
・お引き受けは一都三県なので、**家賃の地域別は RENT_AREAS だけ**に入れる。

--- なぜ build.py の最後で呼ぶのか ---------------------------------------
add_cta.py と同じ。毎月の更新がページを作り直すので、ここで入れないと消える。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = "https://dai1giken.co.jp"

# 一都三県にあたる家賃ページ（rent/ のファイル名）
RENT_AREAS = {"index", "zenkoku", "kanto", "tokyo-ku", "yokohama", "kawasaki", "sagamihara", "saitama", "chiba"}

# ページ → 相談ページの最初の1問（build_consultation.USES の3つめ）
USE = {
    "reform/office": "building", "reform/factory": "factory", "reform/medical": "medical",
    "reform/school": "school", "reform/shop": "building", "reform/restaurant": "building", "reform/welfare": "medical", "reform/warehouse": "factory",
    "nonres/office": "building", "nonres/shop": "building", "nonres/factory": "factory",
    "nonres/warehouse": "factory", "nonres/hospital": "medical", "nonres/school": "school",
}
# 建物を1つに決められない「非住宅」のページは、相談の1問目を選ばない
MANSION_REFORM = {"index", "kyodo", "kyoyo"}

CSS = """<style>
.dgkline{margin:18px 0 0;font-size:14px;line-height:1.8;color:var(--ink2)}
.dgkline a{font-weight:700}
.dgkexit{margin-top:56px;border:1px solid var(--rule);border-top:4px solid var(--shu);background:var(--raise);padding:22px 24px 24px}
.dgkexit .pr{margin:0;font-size:12px;line-height:1.7;color:var(--ink2)}
.dgkexit .pr b{color:var(--ink);margin-right:10px}
.dgkexit h2{display:block;border:0;padding:0;margin:10px 0 0;font-family:var(--jp);font-weight:700;font-size:21px;line-height:1.5}
.dgkexit .lead{margin:8px 0 0;font-size:14.5px;line-height:1.85;color:var(--ink2)}
.dgkexit .ba{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:18px 0 0}
.dgkexit figure{margin:0}
.dgkexit img{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover;background:var(--sunk)}
.dgkexit figcaption{margin-top:5px;font-size:12.5px;line-height:1.6;color:var(--ink2)}
.dgkexit ul{list-style:none;margin:18px 0 0;padding:0;display:grid;grid-template-columns:1fr 1fr;gap:10px}
.dgkexit li a{display:block;height:100%;padding:12px 16px;border:1px solid var(--rule);background:var(--surface);text-decoration:none;color:var(--ink)}
.dgkexit li a:hover{border-color:var(--shu)}
.dgkexit li b{display:block;font-size:15px;line-height:1.6}
.dgkexit li b::after{content:" →";color:var(--shu)}
.dgkexit li span{display:block;font-size:12.5px;line-height:1.6;color:var(--ink2)}
.dgkexit a.go{display:block;margin-top:16px;padding:14px 20px;background:#BE3A22;color:#fff;text-align:center;font-weight:700;font-size:15.5px;text-decoration:none}
.dgkexit a.go:hover{background:#A02F1A}
.dgkexit .co{margin:12px 0 0;font-size:12.5px;line-height:1.7;color:var(--ink2)}
@media (max-width:640px){.dgkexit{padding:18px 16px 20px}.dgkexit ul{grid-template-columns:1fr}.dgkexit h2{font-size:19px}}
@media print{.dgkexit,.dgkline{display:none}}
</style>"""

LEAD = ("このページを作っている第一技研は、マンション・ビルの大規模修繕と外装改修を専門にする"
        "改修工事会社です。東京・神奈川・埼玉・千葉の建物のご相談を承ります。")
KINDS = {
    "mansion": {
        "line": ("大規模修繕の工事をお考えの方へ：", "/gaisou/daikibo-shuzen/"),
        "h2": "マンションの大規模修繕を、足場から防水まで承ります",
        "links": [
            ("/gaisou/daikibo-shuzen/", "マンションの大規模修繕", "工事の範囲と、相談から完成までの流れ"),
            ("/jisseki/", "施工実績の写真", "マンションの工事前と工事後"),
            ("/gaisou/gaiheki-tosou/", "外壁塗装", "ひび割れの補修から塗り替えまで"),
            ("/gaisou/bousui/", "防水・雨漏り", "屋上・バルコニーの改修、雨漏りの調査"),
        ],
    },
    "building": {
        "line": ("ビル・施設の改修をお考えの方へ：", "/gaisou/"),
        "h2": "ビル・施設の外装改修を、足場から防水まで承ります",
        "links": [
            ("/gaisou/", "ビル・施設の外装改修", "オフィス・病院・学校・工場・倉庫"),
            ("/gaisou/bousui/", "防水・雨漏り", "屋上の改修、雨漏りの調査"),
            ("/gaisou/gaiheki-tosou/", "外壁塗装", "ひび割れの補修から塗り替えまで"),
            ("/naisou/office-genjoukaifuku/", "オフィスの原状回復", "事務所の退去・移転"),
        ],
    },
}

# 差し込んだ部分の目印。外すときはこの間を消す
A, Z = "<!-- dgk-exit -->", "<!-- /dgk-exit -->"
RX_OLD = re.compile(re.escape(A) + r".*?" + re.escape(Z) + r"\r?\n", re.S)


def targets() -> list[tuple[Path, str, str]]:
    """(ファイル, 種類, 相談ページの用途)。"""
    out = [(HERE / "index.html", "mansion", "housing")]
    for d in ("deflator", "rent", "reform", "cycle", "nonres"):
        for p in sorted((HERE / d).glob("*.html")):
            key = f"{d}/{p.stem}"
            if d == "rent" and p.stem not in RENT_AREAS:
                continue
            if d == "deflator":
                # 3Dの前置きと同じ分け方（build_deflator.ask3d_block）
                s = p.read_text(encoding="utf-8")
                kind = "building" if "あなたのビル・工場の外壁は" in s else "mansion"
            elif d == "nonres" or (d == "reform" and p.stem not in MANSION_REFORM):
                kind = "building"
            else:
                kind = "mansion"
            out.append((p, kind, "housing" if kind == "mansion" else USE.get(key, "")))
    return out


def _line(kind: str) -> str:
    t, u = KINDS[kind]["line"]
    return f'{A}<p class="dgkline">{t}<a href="{SITE}{u}">第一技研の工事のご案内 →</a></p>{Z}\n'


def _block(kind: str, use: str) -> str:
    k = KINDS[kind]
    lis = "\n".join(f'    <li><a href="{SITE}{u}"><b>{n}</b><span>{d}</span></a></li>'
                    for u, n, d in k["links"])
    q = f"?use={use}" if use else ""
    return f"""{A}<aside class="dgkexit" aria-label="第一技研の工事のご案内">
  <p class="pr"><b>当社のご案内</b>この枠は株式会社第一技研からのご案内です。公表統計ではありません。</p>
  <h2>{k['h2']}</h2>
  <p class="lead">{LEAD}</p>
  <div class="ba">
    <figure><img src="{SITE}/photo/okujou-1.jpg" width="960" height="720" loading="lazy" alt="継ぎ目が傷んだ屋上（工事前）"><figcaption>工事前：継ぎ目が傷んだ屋上</figcaption></figure>
    <figure><img src="{SITE}/photo/okujou-4.jpg" width="960" height="720" loading="lazy" alt="塗膜防水の仕上がり（工事後）"><figcaption>工事後：塗膜防水の仕上がり</figcaption></figure>
  </div>
  <ul>
{lis}
  </ul>
  <a class="go" href="{SITE}/consultation/{q}">建物のことを相談する</a>
  <p class="co">株式会社第一技研（東京都文京区・1996年創業） 特定建設業 東京都知事許可（特-7）第138912号</p>
</aside>{Z}
"""


def insert(s: str, kind: str, use: str) -> str:
    """改行が \\n の HTML に入れる。置き場所が見つからなければ例外（黙って抜けない）。"""
    s = s.replace("</head>", f"{A}{CSS}{Z}\n</head>", 1)
    m = (re.search(r'^  <div class="ans".*?^  </div>\n', s, re.S | re.M)
         or re.search(r'^  <div class="kpis">.*?^  </div>\n', s, re.S | re.M)
         or re.search(r'^  <nav class="sitenav".*?^  </nav>\n', s, re.S | re.M)
         or re.search(r'^  </h1>\n', s, re.M))
    if not m:
        raise ValueError("1行の案内の置き場所が無い")
    s = s[:m.end()] + _line(kind) + s[m.end():]
    if '<nav class="sitenav"' in s:          # 統計トップ：指数パネルの後・Fig. 1 の前
        j = s.index("  <!-- ===== 戸あたり工事金額")
    else:                                    # 3Dの前置きを除いた、最初の section の後
        m = re.search(r'^  <section(?! class="(?:ask3d|cite)").*?</section>\n', s, re.S | re.M)
        if not m:                            # 図表が無い一覧ページは、引用の案内の前
            j = s.index('  <section class="cite">')
        else:
            j = m.end()
            w = re.match(r'\s*<div class="warn">.*?^  </div>\n', s[j:], re.S | re.M)
            j += w.end() if w else 0         # 図の読み方の注意は図から離さない
    return s[:j] + _block(kind, use) + s[j:]


def add(check: bool = False, remove: bool = False) -> int:
    n = 0
    for p, kind, use in targets():
        raw = p.read_bytes().decode("utf-8")
        crlf = "\r\n" in raw
        base = RX_OLD.sub("", raw)
        if remove:
            out = base
        else:
            out = insert(base.replace("\r\n", "\n"), kind, use)
            if crlf:
                out = out.replace("\n", "\r\n")
        if out != raw:
            n += 1
            if not check:
                p.write_bytes(out.encode("utf-8"))
    return n


if __name__ == "__main__":
    c, r = "--check" in sys.argv, "--remove" in sys.argv
    print(f"工事の案内を{'要更新' if c else '外した' if r else '入れた'}ページ: {add(c, r)}件（対象 {len(targets())}件）")
