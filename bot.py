# bot.py
# Discord bot that fetches the ORIGINAL Roblox clothing texture PNG
# from a Roblox clothing asset ID or catalog URL.
#
# Supports:
# - Shirt
# - Pants
# - T-Shirt
#
# Requirements:
# pip install -U py-cord aiohttp python-dotenv
#
# Create a .env file:
# DISCORD_TOKEN=your_token_here

import re
import aiohttp
import discord
from discord.ext import commands
from dotenv import load_dotenv
import os

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
bot = commands.Bot(intents=intents)

ROBLOX_ASSET_API = "https://assetdelivery.roblox.com/v1/asset/?id={}"
ROBLOX_PRODUCT_INFO = "https://economy.roblox.com/v2/assets/{}/details"

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}


def extract_id(text: str):
    """
    Extract Roblox asset ID from:
    - raw ID
    - catalog link
    - marketplace link
    """

    text = text.strip()

    if text.isdigit():
        return text

    patterns = [
        r"catalog/(\d+)",
        r"library/(\d+)",
        r"assets/(\d+)",
        r"id=(\d+)"
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1)

    return None


async def fetch_json(session, url):
    async with session.get(url, headers=HEADERS) as resp:
        if resp.status != 200:
            return None
        return await resp.json()


async def fetch_text(session, url):
    async with session.get(url, headers=HEADERS) as resp:
        if resp.status != 200:
            return None
        return await resp.text()


async def get_texture_asset_id(asset_id):
    """
    Gets internal texture asset ID from shirt/pants asset.
    """

    async with aiohttp.ClientSession() as session:

        # Get clothing XML
        asset_url = ROBLOX_ASSET_API.format(asset_id)

        xml = await fetch_text(session, asset_url)

        if not xml:
            return None

        # Find template texture ID
        patterns = [
            r"<url>http://www\.roblox\.com/asset/\?id=(\d+)</url>",
            r"<url>https://www\.roblox\.com/asset/\?id=(\d+)</url>",
            r"rbxassetid://(\d+)"
        ]

        for pattern in patterns:
            match = re.search(pattern, xml)

            if match:
                return match.group(1)

    return None


@bot.slash_command(
    name="texture",
    description="Get original Roblox clothing texture PNG"
)
async def texture(ctx, item: str):

    await ctx.defer()

    asset_id = extract_id(item)

    if not asset_id:
        return await ctx.respond(
            "❌ Invalid Roblox item link or ID."
        )

    texture_asset_id = await get_texture_asset_id(asset_id)

    if not texture_asset_id:
        return await ctx.respond(
            "❌ Could not locate clothing texture."
        )

    png_url = ROBLOX_ASSET_API.format(texture_asset_id)

    embed = discord.Embed(
        title="Roblox Clothing Texture",
        description=f"Texture Asset ID: `{texture_asset_id}`",
        color=0x020202
    )

    embed.set_image(url=png_url)

    await ctx.respond(
        content=f"Raw texture PNG:\n{png_url}",
        embed=embed
    )


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")


bot.run(TOKEN)