import os
import json
from threading import Thread
import discord
from discord.ext import commands
from flask import Flask

app = Flask('')

@app.route('/')
def home():
    return "CPBL 봇 정상 작동 중!"

def run():
    app.run(host='0.0.0.0', port=8000)

def keep_alive():
    t = Thread(target=run)
    t.start()

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

DATA_FILE = "players.json"
ROLE_NAME = "시즌 참가자"

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

@bot.event
async def on_ready():
    print(f"{bot.user} 24시간 가동 시작!")

# 1. !참가 구단명
@bot.command(name="참가")
async def join(ctx, *, team_name: str = None):
    if not team_name:
        await ctx.send("⚠️ 구단명(또는 닉네임)을 함께 입력해 주세요!\n예시: `!참가 기아타이거즈`")
        return

    data = load_data()
    user_id = str(ctx.author.id)

    if user_id in data:
        info = data[user_id]
        t_name = info["team"] if isinstance(info, dict) else info
        await ctx.send(f"❌ **{ctx.author.display_name}** 님은 이미 이번 시즌에 참가 등록되어 있습니다! (구단: **{t_name}**)")
        return

    data[user_id] = {"team": team_name, "win": 0, "lose": 0}
    save_data(data)

    role = discord.utils.get(ctx.guild.roles, name=ROLE_NAME)
    if role:
        await ctx.author.add_roles(role)

    embed = discord.Embed(
        title="⚾ 2026 컴프야 시즌 참가 완료!",
        description=f"선수: **{ctx.author.display_name}**\n등록 구단: **{team_name}**\n상태: **참가 확정** (`{ROLE_NAME}` 역할 부여됨)",
        color=0x00C853
    )
    await ctx.send(embed=embed)

# 2. !탈퇴
@bot.command(name="탈퇴")
async def leave(ctx):
    data = load_data()
    user_id = str(ctx.author.id)

    if user_id not in data:
        await ctx.send(f"⚠️ **{ctx.author.display_name}** 님은 현재 시즌에 참가 등록되어 있지 않습니다!")
        return

    del data[user_id]
    save_data(data)

    role = discord.utils.get(ctx.guild.roles, name=ROLE_NAME)
    if role and role in ctx.author.roles:
        await ctx.author.remove_roles(role)

    embed = discord.Embed(
        title="🔄 2026 컴프야 시즌 참가 취소 완료",
        description=f"선수: **{ctx.author.display_name}**\n기존 등록 정보가 초기화되었으며, `{ROLE_NAME}` 역할이 회수되었습니다.",
        color=0xFF5252
    )
    await ctx.send(embed=embed)

# 3. !승 (직접 승리 기록)
@bot.command(name="승")
async def add_win(ctx):
    data = load_data()
    user_id = str(ctx.author.id)
    if user_id not in data:
        await ctx.send("⚠️ 먼저 `!참가 구단명`으로 시즌 참가 신청을 해주세요!")
        return
    if isinstance(data[user_id], str):
        data[user_id] = {"team": data[user_id], "win": 0, "lose": 0}

    data[user_id]["win"] += 1
    save_data(data)
    await ctx.send(f"🎉 **{data[user_id]['team']}** 구단 **1승 기록 완료!** (현재 **{data[user_id]['win']}승 {data[user_id]['lose']}패**)")

# 4. !패 (직접 패배 기록)
@bot.command(name="패")
async def add_lose(ctx):
    data = load_data()
    user_id = str(ctx.author.id)
    if user_id not in data:
        await ctx.send("⚠️ 먼저 `!참가 구단명`으로 시즌 참가 신청을 해주세요!")
        return
    if isinstance(data[user_id], str):
        data[user_id] = {"team": data[user_id], "win": 0, "lose": 0}

    data[user_id]["lose"] += 1
    save_data(data)
    await ctx.send(f"😢 **{data[user_id]['team']}** 구단 **1패 기록 완료...** (현재 **{data[user_id]['win']}승 {data[user_id]['lose']}패**)")

# 5. !승취소 / !패취소 (실수 복구용)
@bot.command(name="승취소")
async def cancel_win(ctx):
    data = load_data()
    user_id = str(ctx.author.id)
    if user_id in data and isinstance(data[user_id], dict) and data[user_id]["win"] > 0:
        data[user_id]["win"] -= 1
        save_data(data)
        await ctx.send(f"↩️ **{data[user_id]['team']}** 1승 취소됨 (현재 **{data[user_id]['win']}승 {data[user_id]['lose']}패**)")
    else:
        await ctx.send("⚠️ 취소할 승리 기록이 없습니다.")

@bot.command(name="패취소")
async def cancel_lose(ctx):
    data = load_data()
    user_id = str(ctx.author.id)
    if user_id in data and isinstance(data[user_id], dict) and data[user_id]["lose"] > 0:
        data[user_id]["lose"] -= 1
        save_data(data)
        await ctx.send(f"↩️ **{data[user_id]['team']}** 1패 취소됨 (현재 **{data[user_id]['win']}승 {data[user_id]['lose']}패**)")
    else:
        await ctx.send("⚠️ 취소할 패배 기록이 없습니다.")

# 6. !기록 (내 기록 조회)
@bot.command(name="기록")
async def my_stats(ctx):
    data = load_data()
    user_id = str(ctx.author.id)
    if user_id not in data:
        await ctx.send("⚠️ 아직 시즌에 등록되지 않은 선수입니다. (`!참가 구단명`으로 등록)")
        return

    info = data[user_id]
    if isinstance(info, str):
        info = {"team": info, "win": 0, "lose": 0}

    win = info["win"]
    lose = info["lose"]
    total = win + lose
    win_rate = f"{(win / total * 100):.1f}%" if total > 0 else "0.0%"

    embed = discord.Embed(
        title=f"🏆 {info['team']} 구단 시즌 기록",
        description=(
            f"감독: **{ctx.author.display_name}**\n"
            f"경기 수: **{total}경기**\n"
            f"전적: **{win}승 {lose}패**\n"
            f"승률: **{win_rate}**"
        ),
        color=0x0055FF
    )
    await ctx.send(embed=embed)

# 7. !규정
@bot.command(name="규정")
async def rules(ctx):
    embed = discord.Embed(
        title="📋 2026 컴투스프로야구 리그 공식 규정",
        description="모든 참가 선수는 원활한 리그 진행을 위해 아래 규정을 반드시 숙지해 주세요.",
        color=0xFFAA00
    )
    embed.add_field(
        name="1️⃣ 경기 진행 방식",
        value="• 실시간 대전 9이닝 (연장 승부치기 적용)\n• 방 생성: 홈팀(대진표 상단)이 친선전 방 생성 후 상대 초대",
        inline=False
    )
    embed.add_field(
        name="2️⃣ 로스터 및 투수 규정",
        value="• 참가 신청 시 등록한 구단(또는 스쿼드)만 사용 가능\n• 선발 투수 연투 금지 (직전 경기 등판 선발 투수 휴식 필수)",
        inline=False
    )
    embed.add_field(
        name="3️⃣ 노쇼(부전승) 및 비매너",
        value="• 약속된 경기 시간 15분 초과 지각 시 몰수패 처리\n• 고의 렉 유발, 비매너 채팅 적발 시 즉시 시즌 실격",
        inline=False
    )
    embed.add_field(
        name="4️⃣ 경기 결과 보고",
        value="• 경기 종료 후 **승리 팀**이 최종 스코어 스크린샷과 함께 결과 채널에 업로드",
        inline=False
    )
    embed.set_footer(text="규정 위반 및 이의제기는 운영진에게 문의해 주세요.")
    await ctx.send(embed=embed)

keep_alive()
bot.run(os.environ['TOKEN'])
