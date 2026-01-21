import streamlit as st
import pandas as pd
import numpy as np
import json
import random
from datetime import datetime, timedelta
import time


# ========================
# 🧠 游戏数据模型定义
# ========================

class Player:
    def __init__(self, name, age, position, potential, skill, morale=80):
        self.id = f"ply_{hash(name) % 10000}"
        self.name = name
        self.age = age
        self.position = position
        self.potential = potential  # 50-99
        self.skill = skill  # 50-99
        self.morale = morale
        self.injured = False
        self.injury_days = 0
        self.contract_years = random.randint(1, 5)

    def to_dict(self):
        return {
            "ID": self.id,
            "姓名": self.name,
            "年龄": self.age,
            "位置": self.position,
            "潜力": self.potential,
            "技能": self.skill,
            "士气": self.morale,
            "受伤": "是" if self.injured else "否",
            "合同剩余": f"{self.contract_years}年"
        }


class Club:
    def __init__(self, name="我的俱乐部"):
        self.name = name
        self.money = 10_000_000
        self.reputation = 60
        self.fans_mood = 70  # 0-100
        self.stadium_level = 1
        self.training_center_level = 1
        self.youth_academy_level = 1
        self.medical_center_level = 1
        self.players = []
        self.staff_cost = 0
        self.season = 1

    def add_player(self, player):
        if len(self.players) >= 25:
            return False, "阵容已满！请先解约球员。"
        self.players.append(player)
        self.money -= (player.skill * 10000)
        self.staff_cost += 50000
        return True, f"成功签下 {player.name}！花费 {(player.skill * 10000) // 10000}万元"

    def remove_player(self, player_id):
        p = next((x for x in self.players if x.id == player_id), None)
        if not p:
            return False, "未找到该球员"
        self.players = [x for x in self.players if x.id != player_id]
        refund = p.skill * 5000
        self.money += refund
        self.staff_cost -= 50000
        return True, f"解约 {p.name}，返还 {refund // 10000}万元"

    def get_total_value(self):
        return sum(p.skill * 15000 for p in self.players)

    def get_avg_skill(self):
        return np.mean([p.skill for p in self.players]) if self.players else 50


# 初始化全局状态
if 'game_initialized' not in st.session_state:
    st.session_state.club = Club()
    st.session_state.market = []
    st.session_state.events_log = []
    st.session_state.game_initialized = True
    st.session_state.current_weather = random.choice(["晴朗", "小雨", "暴雨", "大雾"])
    st.session_state.last_update = datetime.now()


# ========================
# 🎮 工具函数
# ========================

def simulate_market():
    """生成转会市场球员"""
    names = ["李明轩", "张伟杰", "陈思远", "王浩然", "赵子豪", "埃里克森", "迭戈", "卢卡"]
    positions = ["前锋", "中场", "后卫", "门将"]
    players = []
    for _ in range(8):
        name = random.choice(names) + str(random.randint(10, 99))
        age = random.randint(18, 35)
        pos = random.choice(positions)
        base = 60 if age < 24 else 70 if age < 30 else 65
        skill = min(95, base + random.randint(-10, 10))
        pot = random.randint(skill, min(99, skill + 15)) if age < 26 else skill
        players.append(Player(name, age, pos, pot, skill))
    return players


def trigger_random_event(club):
    """触发外部变量事件"""
    events = [
        lambda: event_rain(club),
        lambda: event_injury(club),
        lambda: event_fan_protest(club),
        lambda: event_young_star(club),
        lambda: None  # 无事发生
    ]
    selected = random.choices(events, weights=[0.1, 0.15, 0.1, 0.05, 0.6])[0]
    if selected:
        msg = selected()
        if msg:
            club.reputation = max(10, min(100, club.reputation))
            club.fans_mood = max(10, min(100, club.fans_mood))
            return msg
    return None


def event_rain(club):
    weather = random.choice(["暴雨", "大雨", "雷阵雨"])
    club.fans_mood = max(30, club.fans_mood - 10)
    return f"⚠️ 天气预警：{weather}！上座率下降，球迷情绪降低。"


def event_injury(player=None):
    club = st.session_state.club
    injured_players = [p for p in club.players if not p.injured]
    if not injured_players:
        return None
    p = random.choice(injured_players)
    days = random.randint(7, 60)
    p.injured = True
    p.injury_days = days
    return f"🤕 球员 {p.name} 训练中受伤！预计缺阵 {days} 天。"


def event_fan_protest(club):
    if club.fans_mood < 40:
        loss = int(club.money * 0.05)
        club.money -= loss
        return f"🔴 球迷暴动！赞助商撤资，损失 {loss // 10000}万元。"
    return None


def event_young_star(club):
    youth = [p for p in club.players if p.age <= 20 and p.skill >= 80]
    if youth:
        star = random.choice(youth)
        boost = random.randint(5, 10)
        star.morale = min(100, star.morale + boost)
        club.fans_mood = min(100, club.fans_mood + 5)
        return f"🌟 新星闪耀！{star.name} 表现惊艳，全队士气上升！"
    return None


def advance_season():
    club = st.session_state.club
    club.season += 1
    # 时间推进：球员成长/老化
    for p in club.players:
        p.age += 1
        if p.injured:
            p.injury_days -= 30
            if p.injury_days <= 0:
                p.injured = False
                st.session_state.events_log.append(f"✅ {p.name} 已康复归队！")
        # 成长或衰退
        if p.age < 24 and random.random() < 0.6:
            growth = random.randint(1, 3)
            p.skill = min(p.potential, p.skill + growth)
        elif p.age > 32:
            decline = random.randint(1, 2)
            p.skill = max(50, p.skill - decline)
        # 合同减少
        if p.contract_years > 0:
            p.contract_years -= 1
        if p.contract_years == 0:
            msg = f"📢 {p.name} 合同到期自由离队。"
            st.session_state.events_log.append(msg)
            club.remove_player(p.id)

    # 触发赛季事件
    result = run_season_simulation(club)
    st.session_state.events_log.append(result)

    # 随机事件
    event_msg = trigger_random_event(club)
    if event_msg:
        st.session_state.events_log.append(event_msg)

    st.success("🎉 新赛季开始！所有数据已更新。")


def run_season_simulation(club):
    avg = club.get_avg_skill()
    base_rank = 15 - int(avg / 10)
    rank = max(1, min(14, base_rank + random.randint(-2, 2)))
    rewards = [150, 120, 100, 80, 60, 50, 40, 30, 25, 20, 15, 10, 8, 5]
    prize = rewards[rank - 1] * 10000
    club.money += prize
    mood_change = 10 if rank <= 3 else 5 if rank <= 6 else -5 if rank >= 12 else 0
    club.fans_mood = max(10, min(100, club.fans_mood + mood_change))
    return f"🏆 本赛季最终排名第 {rank} 名，获得奖金 {prize // 10000}万元！"


# ========================
# 🖼️ 主界面渲染
# ========================

st.set_page_config(page_title="⚽ 足球俱乐部模拟器", layout="wide")
st.title("⚽ 我的足球俱乐部模拟经营游戏")

# 加载动画（仅首次显示）
if 'show_splash' not in st.session_state:
    with st.spinner("正在加载游戏资源..."):
        time.sleep(1.5)
    st.balloons()
    st.session_state.show_splash = True

club = st.session_state.club

# --- 顶部仪表盘 ---
col1, col2, col3, col4, col5 = st.columns(5)
with col1:
    st.metric("💰 资金", f"{club.money // 10000}万元")
with col2:
    st.metric("🏟️ 声誉", f"{club.reputation}")
with col3:
    st.metric("❤️ 球迷情绪", f"{club.fans_mood}")
with col4:
    st.metric("📅 赛季", f"第 {club.season} 季")
with col5:
    st.metric("☁️ 天气", st.session_state.current_weather)

# --- 日志面板 ---
with st.expander("📜 最近事件", expanded=False):
    if st.session_state.events_log:
        for log in reversed(st.session_state.events_log[-10:]):
            st.text(log)
    else:
        st.text("暂无事件记录。")

# --- 核心功能区 ---
tab1, tab2, tab3, tab4, tab5 = st.tabs(["🏗️ 建设", "👦 青训", "🧑‍🤝‍🧑 转会市场", "⚙️ 战术训练", "📋 球员名单"])

# TAB 1: 建设
with tab1:
    st.subheader("设施升级")
    levels = {
        "球场": club.stadium_level,
        "训练中心": club.training_center_level,
        "青训学院": club.youth_academy_level,
        "医疗中心": club.medical_center_level
    }
    costs = {name: (level + 1) * 50 * 10000 for name, level in levels.items()}

    cols = st.columns(2)
    i = 0
    for name, level in levels.items():
        cost = costs[name]
        with cols[i % 2]:
            if st.button(f"🆙 升级 {name} (Lv{level} → {level + 1}) [{cost // 10000}万元]", key=f"build_{name}"):
                if club.money < cost:
                    st.error("资金不足！")
                else:
                    setattr(club, f"{name.replace(' ', '').replace('学院', '_level')}_level", level + 1)
                    club.money -= cost
                    st.success(f"{name}已升级至 {level + 1} 级！")
        i += 1

# TAB 2: 青训
with tab2:
    st.subheader("青训营招募")
    if st.button("🔍 搜索新苗子"):
        with st.spinner("正在 scout 青训人才..."):
            time.sleep(1)
        candidates = []
        for _ in range(3):
            age = random.randint(16, 19)
            skill = random.randint(55, 70)
            pot = random.randint(max(skill, 70), 90)
            name = random.choice(["小林", "阿杰", "大卫"]) + str(random.randint(1, 99))
            pos = random.choice(["前锋", "中场", "后卫"])
            candidates.append(Player(name, age, pos, pot, skill))
        st.session_state.youth_candidates = candidates

    if 'youth_candidates' in st.session_state:
        for c in st.session_state.youth_candidates:
            col_a, col_b, col_c, col_d = st.columns([2, 1, 1, 1])
            with col_a:
                st.write(f"🎯 {c.name} | {c.age}岁 | {c.position} | 技能:{c.skill} 潜力:{c.potential}")
            with col_b:
                if st.button("签下", key=f"sign_youth_{c.id}"):
                    success, msg = club.add_player(c)
                    if success:
                        st.success(msg)
                        st.session_state.youth_candidates.remove(c)
                    else:
                        st.error(msg)

# TAB 3: 转会市场
with tab3:
    st.subheader("🌍 全球转会市场")
    if st.button("🔄 刷新市场"):
        with st.spinner("连接全球经纪人..."):
            time.sleep(1)
        st.session_state.market = simulate_market()

    if st.session_state.market:
        df_market = pd.DataFrame([p.to_dict() for p in st.session_state.market])
        df_display = df_market[["姓名", "年龄", "位置", "技能", "潜力", "合同剩余"]]
        st.dataframe(df_display, use_container_width=True)

        cols = st.columns(len(st.session_state.market))
        for i, player in enumerate(st.session_state.market):
            with cols[i]:
                price = player.skill * 12000
                if st.button(f"买入 ({price // 10000}万)", key=f"buy_{player.id}"):
                    if club.money < price:
                        st.error("资金不足！")
                    else:
                        success, msg = club.add_player(player)
                        if success:
                            st.success(msg)
                            st.session_state.market.remove(player)
                        else:
                            st.error(msg)

# TAB 4: 战术训练
with tab4:
    st.subheader("战术板设置")
    formation = st.selectbox("阵型", ["4-3-3", "4-4-2", "3-5-2", "5-3-2"])
    style = st.radio("风格", ["进攻", "平衡", "防守"], horizontal=True)
    intensity = st.slider("训练强度", 1, 5, 3)
    st.info(f"当前战术：{formation} | {style}风格 | 强度{intensity}")

    if st.button("📌 应用战术"):
        impact = {"进攻": 5, "平衡": 0, "防守": -3}[style] + intensity
        for p in club.players:
            if not p.injured and random.random() < 0.3:
                p.skill = min(99, p.skill + impact // 5)
        st.success("战术训练完成！部分球员获得微小提升。")

# TAB 5: 球员名单
with tab5:
    st.subheader("当前阵容")
    if not club.players:
        st.warning("暂无球员，请前往转会市场或青训营招募。")
    else:
        df_players = pd.DataFrame([p.to_dict() for p in club.players])
        st.dataframe(df_players, use_container_width=True)

        with st.expander("管理球员"):
            player_names = {p.name: p.id for p in club.players}
            selected_name = st.selectbox("选择球员", list(player_names.keys()))
            selected_id = player_names[selected_name]
            col_x, col_y = st.columns(2)
            with col_x:
                if st.button("📉 解约该球员"):
                    success, msg = club.remove_player(selected_id)
                    if success:
                        st.success(msg)
                    else:
                        st.error(msg)
            with col_y:
                target = next(p for p in club.players if p.id == selected_id)
                if st.button("🏥 强制康复") and target.injured:
                    target.injured = False
                    target.injury_days = 0
                    st.success(f"{target.name} 已强制复出！")

# --- 季节推进按钮 ---
st.markdown("---")
if st.button("⏭️ 进入下个赛季", type="primary"):
    with st.spinner("模拟整个赛季进程..."):
        time.sleep(2)
        advance_season()
        # 清理旧日志
        st.session_state.events_log = st.session_state.events_log[-20:]

# --- 版权信息 ---
st.caption("Powered by Streamlit | © 2025 Football Manager Simulator Team")


