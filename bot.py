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

@bot.command(name="참가")
async def join(ctx, *, team_name: str = None):
    if not team_name:
        await ctx.send("⚠️ 구단명(또는 닉네임)을 함께 입력해 주세요!\n예시: `!참가 기아타이거즈`")
        return

    data = load_data()
    user_id = str(ctx.author.id)

    if user_id in data:
        await ctx.send(f"❌ **{ctx.author.display_name}** 님은 이미 이번 시즌에 참가 등록되어 있습니다! (구단: **{data[user_id]}**)")
        return

    data[user_id] = team_name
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
        description=f"선수: **{ctx.author.display_name}**\n기존 등록 정보가 초기화되었으며, `{ROLE_NAME}` 역할이 회수되었습니다.\n다시 참가하려면 `!참가 구단명`을 입력해 주세요.",
        color=0xFF5252
    )
    await ctx.send(embed=embed)

keep_alive()
bot.run(os.environ['TOKEN'])
