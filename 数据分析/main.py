# -*- coding: utf-8 -*-
"""
一键生成《财富》世界500强（2024）可视化论文式报告（中文图表 + PDF）
--------------------------------------------------------------------
输入：fortune_global500_2024_enriched.csv
输出：
  - output/images/ 目录下的所有PNG图（中文标题/坐标/图例）
  - output/财富世界500强2024_论文式可视化分析报告.pdf
  - output/charts_images.zip（图片打包）

依赖：
  - 必须：pandas, numpy, matplotlib, reportlab
  - 地图（二选一）：
      A) 推荐：geopandas（可直接输出世界地图PNG）
      B) 备选：plotly（输出交互式HTML地图，需要 plotly；如要PNG还需 kaleido）

运行：
  python generate_fortune500_paper_report.py

注意：
  - 中文字体显示依赖你电脑/环境的字体；脚本会自动尝试选择可用中文字体。
"""

import os
import math
import zipfile
from datetime import datetime

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import matplotlib.font_manager as fm

# =========================
# 0) 路径配置
# =========================
DATA_PATH = "fortune_global500_2024_enriched.csv"  # <- 改成你的csv路径（也可用绝对路径）
OUT_DIR = "output"
IMG_DIR = os.path.join(OUT_DIR, "images")
os.makedirs(IMG_DIR, exist_ok=True)

PDF_PATH = os.path.join(OUT_DIR, "财富世界500强2024_论文式可视化分析报告.pdf")
ZIP_PATH = os.path.join(OUT_DIR, "charts_images.zip")

# =========================
# 1) 中文字体（Matplotlib）
# =========================
def pick_chinese_font():
    """尽量选一个存在的中文字体，避免乱码/方框。"""
    candidates = [
        "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "Noto Sans CJK JP",
        "PingFang SC", "Heiti SC", "Source Han Sans SC", "WenQuanYi Micro Hei",
        "Arial Unicode MS"
    ]
    available = {f.name for f in fm.fontManager.ttflist}
    for name in candidates:
        if name in available:
            return name
    return None

CN_FONT = pick_chinese_font()
if CN_FONT:
    plt.rcParams["font.sans-serif"] = [CN_FONT]
plt.rcParams["axes.unicode_minus"] = False


# =========================
# 2) 读取与清洗
# =========================
def parse_money_musd(x):
    """把 '$12,345' 这类字符串转成 float（单位：$M），缺失返回 NaN"""
    if pd.isna(x):
        return np.nan
    s = str(x).strip()
    if s in ["-", "—", ""]:
        return np.nan
    s = s.replace("$", "").replace(",", "")
    try:
        return float(s)
    except Exception:
        return np.nan

def parse_int(x):
    if pd.isna(x):
        return np.nan
    s = str(x).strip()
    if s in ["-", "—", ""]:
        return np.nan
    s = s.replace(",", "")
    try:
        return int(float(s))
    except Exception:
        return np.nan

def parse_pct(x):
    if pd.isna(x):
        return np.nan
    s = str(x).strip()
    if s in ["-", "—", ""]:
        return np.nan
    s = s.replace("%", "").replace(",", "")
    try:
        return float(s)
    except Exception:
        return np.nan

def parse_rank_change(x):
    # Fortune里 "-" 通常表示无变化；按0处理
    if pd.isna(x):
        return 0.0
    s = str(x).strip()
    if s in ["-", "—", ""]:
        return 0.0
    try:
        return float(s)
    except Exception:
        return 0.0

df_raw = pd.read_csv(DATA_PATH)
df = df_raw.copy()

df["revenue_musd"] = df["REVENUES ($M)"].map(parse_money_musd)
df["profit_musd"]  = df["PROFITS ($M)"].map(parse_money_musd)
df["assets_musd"]  = df["ASSETS ($M)"].map(parse_money_musd)

df["employees"]    = df["EMPLOYEES"].map(parse_int)
df["rev_yoy_pct"]  = df["REVENUE PERCENT CHANGE"].map(parse_pct)
df["prof_yoy_pct"] = df["PROFITS PERCENT CHANGE"].map(parse_pct)
df["rank_change"]  = df["CHANGE IN RANK"].map(parse_rank_change)

# 派生指标
df["profit_margin"]  = df["profit_musd"] / df["revenue_musd"]
df["asset_turnover"] = df["revenue_musd"] / df["assets_musd"]

# 人均：$M -> $ -> 万美元/人
df["rev_per_emp_10kusd"]  = (df["revenue_musd"] * 1_000_000 / df["employees"]) / 10_000
df["prof_per_emp_10kusd"] = (df["profit_musd"]  * 1_000_000 / df["employees"]) / 10_000

df = df.replace([np.inf, -np.inf], np.nan)

# =========================
# 3) 中英文映射
# =========================
country_cn = {
    "U.S.":"美国","China":"中国","Saudi Arabia":"沙特阿拉伯","Germany":"德国","Britain":"英国","Japan":"日本",
    "Singapore":"新加坡","France":"法国","Switzerland":"瑞士","Netherlands":"荷兰","South Korea":"韩国",
    "Taiwan":"中国台湾","Spain":"西班牙","India":"印度","Russia":"俄罗斯","Norway":"挪威","Italy":"意大利",
    "Brazil":"巴西","Mexico":"墨西哥","Canada":"加拿大","Thailand":"泰国","Poland":"波兰","Indonesia":"印度尼西亚",
    "Malaysia":"马来西亚","Luxembourg":"卢森堡","Turkey":"土耳其","Ireland":"爱尔兰","Belgium":"比利时",
    "Australia":"澳大利亚","Sweden":"瑞典","Denmark":"丹麦","Austria":"奥地利","Colombia":"哥伦比亚",
    "Portugal":"葡萄牙","United Arab Emirates":"阿联酋"
}

industry_cn = {
    "Aerospace & Defense":"航空航天与国防",
    "Airlines":"航空公司",
    "Apparel":"服装",
    "Banks: Commercial and Savings":"银行：商业储蓄",
    "Beverages":"饮料",
    "Building Materials, Glass":"建材与玻璃",
    "Chemicals":"化工",
    "Computer Software":"计算机软件",
    "Computers, Office Equipment":"计算机与办公设备",
    "Construction and Farm Machinery":"工程与农用机械",
    "Diversified Financials":"多元金融",
    "Electronics, Electrical Equip.":"电子与电气设备",
    "Energy":"能源",
    "Engineering & Construction":"工程建设",
    "Entertainment":"娱乐",
    "Food & Drug Stores":"食品与药品零售",
    "Food Consumer Products":"食品消费品",
    "Food Production":"食品生产",
    "Food Services":"餐饮服务",
    "General Merchandisers":"综合零售",
    "Health Care: Insurance and Managed Care":"医疗健康：保险与管理医疗",
    "Health Care: Medical Facilities":"医疗健康：医疗机构",
    "Health Care: Pharmacy and Other Services":"医疗健康：药房与服务",
    "Homebuilders":"住宅开发",
    "Household and Personal Products":"家居与个人护理",
    "Industrial Machinery":"工业机械",
    "Information Technology Services":"信息技术服务",
    "Insurance: Life, Health (Mutual)":"保险：寿险与健康险（互助）",
    "Insurance: Life, Health (stock)":"保险：寿险与健康险（股份）",
    "Insurance: Property and Casualty (Mutual)":"保险：财产与意外险（互助）",
    "Insurance: Property and Casualty (Stock)":"保险：财产与意外险（股份）",
    "Internet Services and Retailing":"互联网服务与零售",
    "Mail, Package, and Freight Delivery":"邮政快递与货运",
    "Medical Products and Equipment":"医疗产品与设备",
    "Metals":"金属",
    "Mining, Crude-Oil Production":"采矿与原油生产",
    "Motor Vehicles & Parts":"汽车与零部件",
    "Network and Other Communications Equipment":"网络与通信设备",
    "Oil and Gas Equipment, Services":"油气设备与服务",
    "Petroleum Refining":"石油炼化",
    "Pharmaceuticals":"制药",
    "Pipelines":"管道运输",
    "Railroads":"铁路运输",
    "Real estate":"房地产",
    "Semiconductors and Other Electronic Components":"半导体与电子元件",
    "Shipping":"航运",
    "Specialty Retailers":"专业零售",
    "Telecommunications":"电信",
    "Textiles":"纺织",
    "Tobacco":"烟草",
    "Trading":"贸易",
    "Transportation and Logistics":"交通运输与物流",
    "Utilities":"公用事业",
    "Wholesalers: Electronics and Office Equipment":"批发：电子与办公设备",
    "Wholesalers: Food and Grocery":"批发：食品与杂货",
    "Wholesalers: Health Care":"批发：医疗健康",
}

df["国家_中文"] = df["COUNTRY"].map(country_cn).fillna(df["COUNTRY"])
df["行业_中文"] = df["INDUSTRY"].map(industry_cn).fillna(df["INDUSTRY"])


# =========================
# 4) 工具函数
# =========================
def save_fig(fig, filename):
    path = os.path.join(IMG_DIR, filename)
    fig.savefig(path, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return path

def billions_from_musd(x_musd):
    # $M -> $B
    return x_musd / 1000.0

def hundred_musd_to_yi_usd(x_musd):
    # $M -> 亿美元（1亿 = 100M）
    return x_musd / 100.0


# =========================
# 5) 生成图表（方向1/2/3/4/7 + 你要的2张）
# =========================
generated_images = {}

# ---- 图A：行业气泡（你截图那种）----
def plot_industry_bubble_mean_rev_vs_mean_margin(top_n=20):
    ind_stats = (
        df.groupby(["INDUSTRY","行业_中文"], dropna=False)
          .agg(企业数量=("NAME", "size"),
               平均营收_MUSD=("revenue_musd", "mean"),
               平均利润率=("profit_margin", "mean"))
          .reset_index()
          .dropna(subset=["平均营收_MUSD","平均利润率"])
          .sort_values("企业数量", ascending=False)
          .head(top_n)
    )
    ind_stats["平均营收_亿美元"] = hundred_musd_to_yi_usd(ind_stats["平均营收_MUSD"])

    fig, ax = plt.subplots(figsize=(13, 7))
    sizes = (ind_stats["企业数量"] / ind_stats["企业数量"].max()) * 350 + 40
    ax.scatter(ind_stats["平均营收_亿美元"], ind_stats["平均利润率"], s=sizes, alpha=0.85)

    ax.axhline(0, linestyle="--", linewidth=1, alpha=0.6)
    ax.set_title("行业平均营收 vs 平均利润率（气泡大小=企业数量）")
    ax.set_xlabel("平均营收（亿美元）")
    ax.set_ylabel("平均利润率")

    ax.xaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))

    for _, r in ind_stats.iterrows():
        ax.text(r["平均营收_亿美元"], r["平均利润率"],
                f" {r['行业_中文']}（{int(r['企业数量'])}）",
                fontsize=9)

    plt.tight_layout()
    return save_fig(fig, "图A_行业气泡_平均营收vs平均利润率.png")

generated_images["图A_行业气泡"] = plot_industry_bubble_mean_rev_vs_mean_margin(top_n=20)


# ---- 图B：全球地图（你要的全球地图分布图）----
country_to_iso3 = {
    "U.S.":"USA", "China":"CHN", "Saudi Arabia":"SAU", "Germany":"DEU", "Britain":"GBR",
    "Japan":"JPN", "Singapore":"SGP", "France":"FRA", "Switzerland":"CHE", "Netherlands":"NLD",
    "South Korea":"KOR", "Taiwan":"TWN", "Spain":"ESP", "India":"IND", "Russia":"RUS",
    "Norway":"NOR", "Italy":"ITA", "Brazil":"BRA", "Mexico":"MEX", "Canada":"CAN",
    "Thailand":"THA", "Poland":"POL", "Indonesia":"IDN", "Malaysia":"MYS", "Luxembourg":"LUX",
    "Turkey":"TUR", "Ireland":"IRL", "Belgium":"BEL", "Australia":"AUS", "Sweden":"SWE",
    "Denmark":"DNK", "Austria":"AUT", "Colombia":"COL", "Portugal":"PRT",
    "United Arab Emirates":"ARE",
}

def plot_world_map_company_count():
    country_count = (
        df.groupby("COUNTRY")["NAME"].size()
          .reset_index(name="上榜公司数量")
    )
    country_count["iso_a3"] = country_count["COUNTRY"].map(country_to_iso3)

    # 优先 geopandas 输出 PNG
    try:
        import geopandas as gpd
        world = gpd.read_file(gpd.datasets.get_path("naturalearth_lowres"))
        world2 = world.merge(country_count[["iso_a3","上榜公司数量"]], on="iso_a3", how="left")
        world2["上榜公司数量"] = world2["上榜公司数量"].fillna(0)

        fig, ax = plt.subplots(figsize=(15, 8))
        world2.plot(
            column="上榜公司数量",
            ax=ax,
            legend=True,
            linewidth=0.4,
            edgecolor="0.7",
            legend_kwds={"label": "上榜公司数量（家）", "shrink": 0.6}
        )
        ax.set_title("《财富》世界500强（2024）地理分布（按国家/地区上榜公司数量）")
        ax.set_axis_off()
        plt.tight_layout()
        return save_fig(fig, "图B_全球地图_上榜公司数量.png")

    except Exception as e:
        # 备选 plotly 输出 HTML
        try:
            import plotly.express as px
            out_html = os.path.join(OUT_DIR, "图B_全球地图_上榜公司数量.html")
            fig = px.choropleth(
                country_count.dropna(subset=["iso_a3"]),
                locations="iso_a3",
                color="上榜公司数量",
                hover_name="COUNTRY",
                title="《财富》世界500强（2024）地理分布（按国家/地区上榜公司数量）",
            )
            fig.update_layout(
                font=dict(family="Microsoft YaHei, SimHei, Noto Sans CJK SC", size=14)
            )
            fig.write_html(out_html, include_plotlyjs="cdn")
            print("提示：geopandas 不可用，已输出交互式地图HTML：", out_html)
            return out_html
        except Exception as e2:
            print("地图绘制失败。请安装 geopandas 或 plotly。")
            print("geopandas错误：", e)
            print("plotly错误：", e2)
            return None

generated_images["图B_全球地图"] = plot_world_map_company_count()


# ---- 方向1：国家Top10（数量/收入）----
country_count = df.groupby("国家_中文")["NAME"].size().sort_values(ascending=False).head(10)
fig = plt.figure(figsize=(9, 5.3))
ax = fig.add_subplot(111)
ax.barh(country_count.index[::-1], country_count.values[::-1])
ax.set_title("国家/地区上榜公司数量 Top10（《财富》世界500强 2024）")
ax.set_xlabel("公司数量（家）")
for y, v in enumerate(country_count.values[::-1]):
    ax.text(v, y, f"  {int(v)}", va="center")
generated_images["图1_国家公司数量Top10"] = save_fig(fig, "图1_国家公司数量Top10.png")

country_rev = df.groupby("国家_中文")["revenue_musd"].sum().sort_values(ascending=False).head(10)
fig = plt.figure(figsize=(9, 5.3))
ax = fig.add_subplot(111)
vals = billions_from_musd(country_rev.values)
ax.barh(country_rev.index[::-1], vals[::-1])
ax.set_title("国家/地区总收入 Top10（单位：十亿美元）")
ax.set_xlabel("总收入（十亿美元）")
ax.xaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
for y, v in enumerate(vals[::-1]):
    ax.text(v, y, f"  {v:,.0f}", va="center")
generated_images["图2_国家总收入Top10"] = save_fig(fig, "图2_国家总收入Top10.png")


# ---- 方向1延伸：国家×行业热力图（数量）----
top_countries = df.groupby("国家_中文")["NAME"].size().sort_values(ascending=False).head(10).index
top_industries = df.groupby("行业_中文")["NAME"].size().sort_values(ascending=False).head(12).index
pivot = pd.pivot_table(
    df[df["国家_中文"].isin(top_countries) & df["行业_中文"].isin(top_industries)],
    index="国家_中文", columns="行业_中文", values="NAME", aggfunc="count", fill_value=0
)
fig = plt.figure(figsize=(12, 6.2))
ax = fig.add_subplot(111)
im = ax.imshow(pivot.values, aspect="auto")
ax.set_title("国家/地区 × 行业：公司数量热力图（Top10国家 × Top12行业）")
ax.set_xlabel("行业")
ax.set_ylabel("国家/地区")
ax.set_xticks(range(pivot.shape[1]))
ax.set_xticklabels(pivot.columns, rotation=45, ha="right")
ax.set_yticks(range(pivot.shape[0]))
ax.set_yticklabels(pivot.index)
cbar = fig.colorbar(im, ax=ax)
cbar.set_label("公司数量（家）")
generated_images["图3_国家行业热力图"] = save_fig(fig, "图3_国家行业热力图_公司数量.png")


# ---- 方向2：行业总收入/总利润Top10 + 利润率箱线图 ----
ind_rev = df.groupby("行业_中文")["revenue_musd"].sum().sort_values(ascending=False).head(10)
fig = plt.figure(figsize=(10, 5.6))
ax = fig.add_subplot(111)
vals = billions_from_musd(ind_rev.values)
ax.barh(ind_rev.index[::-1], vals[::-1])
ax.set_title("行业总收入 Top10（单位：十亿美元）")
ax.set_xlabel("总收入（十亿美元）")
ax.xaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
for y, v in enumerate(vals[::-1]):
    ax.text(v, y, f"  {v:,.0f}", va="center")
generated_images["图4_行业总收入Top10"] = save_fig(fig, "图4_行业总收入Top10.png")

ind_prof = df.groupby("行业_中文")["profit_musd"].sum().sort_values(ascending=False).head(10)
fig = plt.figure(figsize=(10, 5.6))
ax = fig.add_subplot(111)
vals = billions_from_musd(ind_prof.values)
ax.barh(ind_prof.index[::-1], vals[::-1])
ax.set_title("行业总利润 Top10（单位：十亿美元）")
ax.set_xlabel("总利润（十亿美元）")
ax.xaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
for y, v in enumerate(vals[::-1]):
    ax.text(v, y, f"  {v:,.0f}", va="center")
generated_images["图5_行业总利润Top10"] = save_fig(fig, "图5_行业总利润Top10.png")

top12_by_n = df.groupby("行业_中文")["NAME"].size().sort_values(ascending=False).head(12).index.tolist()
box_data = [df.loc[df["行业_中文"] == ind, "profit_margin"].dropna().values for ind in top12_by_n]
fig = plt.figure(figsize=(12, 6.4))
ax = fig.add_subplot(111)
ax.boxplot(box_data, labels=top12_by_n, showfliers=False)
ax.set_title("行业利润率分布（Top12行业，箱线图）")
ax.set_ylabel("利润率（利润/收入）")
ax.axhline(0, linewidth=1)
ax.set_xticklabels(top12_by_n, rotation=35, ha="right")
generated_images["图6_行业利润率箱线图"] = save_fig(fig, "图6_行业利润率箱线图_Top12.png")


# ---- 方向3：效率散点 + 人均Top榜 ----
tmp = df[["NAME","profit_margin","asset_turnover","revenue_musd","行业_中文"]].dropna()
top8_ind = df["行业_中文"].value_counts().head(8).index.tolist()
tmp = tmp.copy()
tmp["行业分组"] = tmp["行业_中文"].where(tmp["行业_中文"].isin(top8_ind), "其他")

fig = plt.figure(figsize=(10, 6))
ax = fig.add_subplot(111)
for ind, sub in tmp.groupby("行业分组"):
    sizes = (sub["revenue_musd"] / sub["revenue_musd"].max()) * 150 + 12
    ax.scatter(sub["asset_turnover"], sub["profit_margin"], s=sizes, label=ind, alpha=0.75)
ax.set_title("公司效率散点：资产周转 vs 利润率（气泡大小=收入规模）")
ax.set_xlabel("资产周转（收入/资产）")
ax.set_ylabel("利润率（利润/收入）")
ax.axhline(0, linewidth=1)
ax.axvline(0, linewidth=1)
ax.legend(title="行业分组", loc="best", fontsize=9)

# 标注“效率综合得分”Top若干
tmp2 = tmp.copy()
tmp2["score"] = (tmp2["profit_margin"].rank(pct=True) + tmp2["asset_turnover"].rank(pct=True))
for _, r in tmp2.sort_values("score", ascending=False).head(10).iterrows():
    ax.text(r["asset_turnover"], r["profit_margin"], " " + str(r["NAME"]), fontsize=8)

generated_images["图7_效率散点"] = save_fig(fig, "图7_效率散点_利润率vs资产周转.png")

top_rev_emp = df[["NAME","rev_per_emp_10kusd"]].dropna().sort_values("rev_per_emp_10kusd", ascending=False).head(15)
fig = plt.figure(figsize=(10, 6))
ax = fig.add_subplot(111)
ax.barh(top_rev_emp["NAME"][::-1], top_rev_emp["rev_per_emp_10kusd"][::-1])
ax.set_title("人均收入 Top15 公司（单位：万美元/人）")
ax.set_xlabel("人均收入（万美元/人）")
ax.xaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
for y, v in enumerate(top_rev_emp["rev_per_emp_10kusd"][::-1]):
    ax.text(v, y, f"  {v:,.0f}", va="center", fontsize=9)
generated_images["图8_人均收入Top15"] = save_fig(fig, "图8_人均收入Top15.png")

top_prof_emp = df[["NAME","prof_per_emp_10kusd","profit_musd"]].dropna()
top_prof_emp = top_prof_emp[top_prof_emp["profit_musd"] > 0].sort_values("prof_per_emp_10kusd", ascending=False).head(15)
fig = plt.figure(figsize=(10, 6))
ax = fig.add_subplot(111)
ax.barh(top_prof_emp["NAME"][::-1], top_prof_emp["prof_per_emp_10kusd"][::-1])
ax.set_title("人均利润 Top15 公司（单位：万美元/人）")
ax.set_xlabel("人均利润（万美元/人）")
ax.xaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.1f}"))
for y, v in enumerate(top_prof_emp["prof_per_emp_10kusd"][::-1]):
    ax.text(v, y, f"  {v:,.1f}", va="center", fontsize=9)
generated_images["图9_人均利润Top15"] = save_fig(fig, "图9_人均利润Top15.png")


# ---- 方向4：排名变动Top20 + 排名变动 vs 收入增速 ----
rc = df[["NAME","rank_change"]].copy().sort_values("rank_change")
combo = pd.concat([rc.head(10), rc.tail(10)], axis=0)

fig = plt.figure(figsize=(10, 6.4))
ax = fig.add_subplot(111)
ax.barh(combo["NAME"], combo["rank_change"])
ax.set_title("排名变动最大公司（下降/提升）Top20")
ax.set_xlabel("排名变动（正=提升，负=下降）")
ax.axvline(0, linewidth=1)
generated_images["图10_排名变动Top20"] = save_fig(fig, "图10_排名变动Top20.png")

tmp = df[["rank_change","rev_yoy_pct"]].dropna()
fig = plt.figure(figsize=(9.5, 6))
ax = fig.add_subplot(111)
ax.scatter(tmp["rev_yoy_pct"], tmp["rank_change"], alpha=0.7)
ax.set_title("排名变动 vs 收入增速（散点）")
ax.set_xlabel("收入增速（%）")
ax.set_ylabel("排名变动（正=提升）")
ax.axhline(0, linewidth=1)
ax.axvline(0, linewidth=1)

# 趋势线 + 相关系数
if len(tmp) >= 3:
    x = tmp["rev_yoy_pct"].values
    y = tmp["rank_change"].values
    m, b = np.polyfit(x, y, 1)
    xs = np.linspace(np.nanmin(x), np.nanmax(x), 200)
    ax.plot(xs, m*xs + b, linewidth=2)
    r = np.corrcoef(x, y)[0, 1]
    ax.text(0.02, 0.95, f"皮尔逊相关系数 r = {r:.2f}", transform=ax.transAxes, va="top")

generated_images["图11_排名变动vs收入增速"] = save_fig(fig, "图11_排名变动vs收入增速.png")


# ---- 方向7：公司四象限 + 行业四象限 ----
tmp = df[["NAME","rev_yoy_pct","profit_margin","revenue_musd","行业_中文"]].dropna()
# 可视化范围裁剪（仅影响显示）
tmp = tmp[(tmp["rev_yoy_pct"].between(-60, 120)) & (tmp["profit_margin"].between(-0.5, 0.6))].copy()
top8_ind = df["行业_中文"].value_counts().head(8).index.tolist()
tmp["行业分组"] = tmp["行业_中文"].where(tmp["行业_中文"].isin(top8_ind), "其他")

fig = plt.figure(figsize=(10, 6.3))
ax = fig.add_subplot(111)
for ind, sub in tmp.groupby("行业分组"):
    sizes = (sub["revenue_musd"] / sub["revenue_musd"].max()) * 160 + 12
    ax.scatter(sub["rev_yoy_pct"], sub["profit_margin"], s=sizes, alpha=0.75, label=ind)
ax.axvline(0, linewidth=1)
ax.axhline(0, linewidth=1)
ax.set_title("公司四象限：增长（收入增速）× 盈利（利润率）")
ax.set_xlabel("收入增速（%）")
ax.set_ylabel("利润率（利润/收入）")
ax.legend(title="行业分组", loc="best", fontsize=9)

# 标注：收入规模最大 + 利润率最高
top_rev = tmp.sort_values("revenue_musd", ascending=False).head(3)
top_pm  = tmp.sort_values("profit_margin", ascending=False).head(3)
ann = pd.concat([top_rev, top_pm]).drop_duplicates(subset=["NAME"]).head(6)
for _, r in ann.iterrows():
    ax.text(r["rev_yoy_pct"], r["profit_margin"], " " + str(r["NAME"]), fontsize=8)

generated_images["图12_公司四象限"] = save_fig(fig, "图12_公司四象限_增长x盈利.png")

g = df.groupby("行业_中文").agg(
    total_rev=("revenue_musd", "sum"),
    total_prof=("profit_musd", "sum"),
    mean_rev_yoy=("rev_yoy_pct", "mean")
).reset_index()

g["weighted_profit_margin"] = g["total_prof"] / g["total_rev"]
g = g.replace([np.inf, -np.inf], np.nan).dropna(subset=["mean_rev_yoy","weighted_profit_margin","total_rev"])
g = g.sort_values("total_rev", ascending=False).head(20)

fig = plt.figure(figsize=(10, 6.3))
ax = fig.add_subplot(111)
sizes = (g["total_rev"] / g["total_rev"].max()) * 220 + 30
ax.scatter(g["mean_rev_yoy"], g["weighted_profit_margin"], s=sizes, alpha=0.8)
ax.axvline(0, linewidth=1)
ax.axhline(0, linewidth=1)
ax.set_title("行业四象限：平均收入增速 ×（加权）利润率（Top20行业）")
ax.set_xlabel("平均收入增速（%）")
ax.set_ylabel("加权利润率（行业总利润/行业总收入）")
for _, r in g.iterrows():
    ax.text(r["mean_rev_yoy"], r["weighted_profit_margin"], " " + str(r["行业_中文"]), fontsize=8)

generated_images["图13_行业四象限"] = save_fig(fig, "图13_行业四象限_Top20.png")



# =========================
# 7) 打包图片
# =========================
with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as z:
    for fn in os.listdir(IMG_DIR):
        if fn.lower().endswith(".png"):
            z.write(os.path.join(IMG_DIR, fn), arcname=f"images/{fn}")
print("图片打包完成：", ZIP_PATH)

print("\n=== 生成结果 ===")
print("图片目录：", IMG_DIR)
print("PDF报告：", PDF_PATH)
print("ZIP：", ZIP_PATH)
if generated_images.get("图B_全球地图") and str(generated_images["图B_全球地图"]).lower().endswith(".html"):
    print("地图HTML：", generated_images["图B_全球地图"])
