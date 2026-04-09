import discord
import asyncio
import json
import os
from dotenv import load_dotenv  # <-- NEW IMPORT

# --- LOAD HIDDEN VARIABLES ---
load_dotenv()

# --- 1. BOT SETUP & INTENTS ---
intents = discord.Intents.default()
intents.voice_states = True

client = discord.Client(intents=intents)


# --- 2. HELPER FUNCTION: LOAD USERS ---
def load_intros():
    try:
        with open('users.json', 'r') as file:
            return json.load(file)
    except FileNotFoundError:
        print("⚠️ Warning: users.json file not found. Creating a blank one.")
        with open('users.json', 'w') as file:
            json.dump({}, file)
        return {}
    except json.JSONDecodeError:
        print("⚠️ Error: users.json is formatted incorrectly.")
        return {}


# --- 3. HELPER: PLAY INTRO MUSIC ---
async def play_intro_music(member, target_channel):
    intros = load_intros()
    member_id_str = str(member.id)

    if member_id_str in intros:
        file_name = intros[member_id_str]
        music_folder = "music"
        audio_path = os.path.join(music_folder, file_name)

        if not os.path.exists(audio_path):
            print(f"⚠️ Error: {file_name} is missing from the 'music' folder!")
            return

        print(f"🎤 {member.name} entered {target_channel.name}! Playing {file_name}...")

        vc = discord.utils.get(client.voice_clients, guild=member.guild)

        try:
            if not vc:
                vc = await target_channel.connect()
            elif vc.channel != target_channel:
                await vc.move_to(target_channel)

            if vc.is_playing():
                vc.stop()

            # Pass the audio_path to FFmpeg
            vc.play(discord.FFmpegPCMAudio(audio_path))

            while vc.is_playing():
                await asyncio.sleep(1)

            await vc.disconnect()
            print(f"👋 Finished playing for {member.name}. Disconnected.")

        except Exception as e:
            print(f"❌ An error occurred with voice connection: {e}")


# --- 4. EVENT: BOT IS ONLINE ---
@client.event
async def on_ready():
    print(f'🔥 {client.user} has successfully connected to Discord!')
    print('Ready to monitor voice channels...')


# --- 5. EVENT: MONITORING VOICE CHANNELS ---
@client.event
async def on_voice_state_update(member, before, after):
    if member.bot:
        return

    # SCENARIO A: User joins a channel from being completely disconnected
    if before.channel is None and after.channel is not None:
        await play_intro_music(member, after.channel)

    # SCENARIO B: User moves from one voice channel to another
    elif before.channel is not None and after.channel is not None and before.channel != after.channel:
        await play_intro_music(member, after.channel)


# --- 6. RUN THE BOT SECURELY ---
# Grab the token from the .env file safely
TOKEN = os.getenv('DISCORD_TOKEN')

if not TOKEN:
    print("🚨 Error: DISCORD_TOKEN not found! Make sure your .env file is set up correctly.")
else:
    client.run(TOKEN)