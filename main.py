import os
import discord
from discord import app_commands
from datetime import datetime
from zoneinfo import ZoneInfo

# --- CONFIGURATION ---
# It's best practice to use an environment variable for your token.
# You can also hardcode it for simplicity: BOT_TOKEN = "YOUR_TOKEN_HERE"
BOT_TOKEN = os.getenv("DISCORD_TOKEN")
if not BOT_TOKEN:
    print("Error: DISCORD_TOKEN environment variable not set.")
    exit()

COUNTRY_NAMES = {
    "AU": "Australia",
    "CA": "Canada",
    "GB": "United Kingdom",
    "US": "United States",
    "IE": "Ireland",
    "NZ": "New Zealand",
}

country_choices_list = [
    app_commands.Choice(name=name, value=code)
    for code, name in COUNTRY_NAMES.items()
]

# --- TIMEZONE MAPPING ---
# Maps 2-letter country codes to a list of IANA timezone database names.
# For larger countries, multiple representative timezones are provided.
TIMEZONES = {
    "AU": [
        ("AWST", "Australia/Perth"),
        ("ACST", "Australia/Darwin"),
        ("AEST", "Australia/Sydney"),
    ],
    "CA": [
        ("PST", "America/Vancouver"),
        ("MST", "America/Edmonton"),
        ("CST", "America/Winnipeg"),
        ("EST", "America/Toronto"),
    ],
    "GB": [
        ("GMT/BST", "Europe/London"),
    ],
    "US": [
        ("PST", "America/Los_Angeles"),
        ("MST", "America/Denver"),
        ("CST", "America/Chicago"),
        ("EST", "America/New_York"),
    ],
    "IE": [
        ("GMT/IST", "Europe/Dublin"),
    ],
    "NZ": [
        ("NZST", "Pacific/Auckland"),
    ],
}

# --- BOT SETUP ---
class TimeBotClient(discord.Client):
    def __init__(self):
        # Intents are required to specify what events the bot needs to receive.
        intents = discord.Intents.default()
        super().__init__(intents=intents)
        # The command tree is where slash commands are registered.
        self.tree = app_commands.CommandTree(self)

    async def on_ready(self):
        # This function is called when the bot is connected and ready.
        await self.tree.sync()
        print(f"Logged in as {self.user} (ID: {self.user.id})")
        print("Bot is ready and commands are synced.")

client = TimeBotClient()


# --- SLASH COMMAND DEFINITION ---
@client.tree.command(name="time", description="Get the local time for a country.")
@app_commands.describe(
    country_code="The 2-letter code for the country (e.g., US, GB, CA)."
)
@app_commands.choices(
    country_code=country_choices_list
)
async def time_command(interaction: discord.Interaction, country_code: str):
    """Handler for the /time slash command."""

    normalized_code = "GB" if country_code.upper() == "UK" else country_code.upper()

    if normalized_code in TIMEZONES:
        # Get the current date in UTC to use as the reference point for "today".
        utc_date = datetime.now(ZoneInfo("UTC")).date()

        country_name = COUNTRY_NAMES.get(country_code, country_code)
        tz_list = TIMEZONES[normalized_code]
        response_lines = []

        for tz_short, tz_full in tz_list:
            try:
                # Get the current date and time in the specified timezone
                zone = ZoneInfo(tz_full)
                local_time = datetime.now(zone)
                target_date = local_time.date()

                # --- Relative Day Logic ---
                # Compare the target's date with the reference UTC date.
                date_difference = (target_date - utc_date).days
                
                if date_difference == -1:
                    relative_day_str = "Yesterday"
                elif date_difference == 0:
                    relative_day_str = "Today"
                elif date_difference == 1:
                    relative_day_str = "Tomorrow"
                else:
                    # Fallback for large timezone differences, though unlikely for these locations.
                    relative_day_str = "" 

                # Format the time string
                time_str = local_time.strftime("%I:%M %p")
                
                # Format the day string to include the relative day
                day_str = local_time.strftime("%A") # e.g., "Tuesday"
                full_day_info = f"{relative_day_str}" if relative_day_str else day_str
                
                # Combine them into a two-line entry
                response_lines.append(f"**{tz_short}:** {time_str} *({full_day_info})*")

            except Exception as e:
                print(f"Error processing timezone {tz_full}: {e}")
                response_lines.append(f"Could not retrieve time for {tz_short}.")
        
        response_content = f"### Current Time in {country_name}\n\n" + "\n".join(response_lines)
        await interaction.response.send_message(response_content, ephemeral=True)

    else:
        await interaction.response.send_message(
            f"Error: Country code '{country_code}' is not supported.", ephemeral=True
        )

# --- RUN THE BOT ---
client.run(BOT_TOKEN)
