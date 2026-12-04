#NOTES FOR BOT:
#ALWAYS RUN THE BOT IN THE SAME DIRECTORY AS THE WEBPAGE_CONTENT FILES
#ALWAYS CHECK IF script_running.lock IS DELETED BEFORE STARTING THE BOT

import logging
from telegram.utils.request import Request
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackQueryHandler, CallbackContext
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, InputFile
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta
from pytz import utc
import pickle
import time
import os
import re
from functools import partial
from telegram import ParseMode, Bot
import time
from telegram.error import RetryAfter
import threading
import signal
import sys
from apscheduler.executors.pool import ThreadPoolExecutor
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.schedulers.blocking import BlockingScheduler
from types import SimpleNamespace
from telegram import Update, Chat, Message, User, CallbackQuery
from decimal import Decimal, getcontext

# Enable logging
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

logging.getLogger('apscheduler').setLevel(logging.WARNING)

# Define your bot token
TOKEN = ""  # Pumpkin

# Store the startup time
startup_time = time.time()

# File to store custom welcome messages
WELCOME_MESSAGES_FILE = "welcome_messages.pkl"

# File to store GM notification status
GM_NOTIFICATION_FILE = "gm_notification.pkl"

# Define the currencies
CURRENCIES = ["$LUNA", "$Dinheiros", "$Reis", "$Escudos", "$AMG", "$ARK", "$TRS", "$DANU", "$ALEM", "$PLASMA", "$DMT"]

# Define a global variable to store the previous menu state
previous_menu = None

# Initialize a stack to store menu history
menu_history = []

# Define the interval for checking the file (in seconds)
CHECK_INTERVAL = 2

getcontext().prec = 14

# Dictionary to store the last read content of each file
last_read_content = {}

# File to store currency activation status
CURRENCY_ACTIVATION_FILE = "currency_activation_status.pkl"

# Bot API credentials are supplied through the environment, never committed here.
# Each environment variable corresponds to one bot's public link configuration.
bot_link_config = {
    "TELEGRAM_BOT_TOKEN_TIMETRAVELERS": {
        "telegram": "https://t.me/timetravelersdmt",
        "website": "https://dioalmaprotocol.pt/"
    },
    "TELEGRAM_BOT_TOKEN_STARSHIP": {
        "telegram": "https://t.me/starshipserenity",
        "website": "https://dioalmaprotocol.pt/"
    },
    "TELEGRAM_BOT_TOKEN_DIOALMAPROTOCOL": {
        "telegram": "https://t.me/dioalmaprotocol",
        "website": "https://dioalmaprotocol.pt/"
    },
    "TELEGRAM_BOT_TOKEN_ULURUTRIBE": {
        "telegram": "https://t.me/theulurutribeark",
        "website": "https://dioalmaprotocol.pt/"
    },
    "TELEGRAM_BOT_TOKEN_DRUIDSGLADE": {
        "telegram": "https://t.me/druidsglade",
        "website": "https://dioalmaprotocol.pt/"
    },
    "TELEGRAM_BOT_TOKEN_TRIBUDAMOR": {
        "telegram": "https://t.me/tribudamor",
        "website": "https://dioalmaprotocol.pt/"
    },
    "TELEGRAM_BOT_TOKEN_DRAGONSMAGICK": {
        "telegram": "https://t.me/dragonsmagick",
        "website": "https://dioalmaprotocol.pt/"
    },
    "TELEGRAM_BOT_TOKEN_WHITEPEARL_AMG_1": {
        "telegram": "https://t.me/thewhitepearlamg",
        "website": "https://dioalmaprotocol.pt/"
    },
    "TELEGRAM_BOT_TOKEN_WHITEPEARL_AMG_2": {
        "telegram": "https://t.me/thewhitepearlamg",
        "website": "https://dioalmaprotocol.pt/"
    },
    "TELEGRAM_BOT_TOKEN_WHITEPEARL_AMG_3": {
        "telegram": "https://t.me/thewhitepearlamg",
        "website": "https://dioalmaprotocol.pt/"
    }
}

bot_links = {}
for token_env, links in bot_link_config.items():
    token = os.environ.get(token_env, "").strip()
    if token:
        bot_links[token] = links

if not bot_links:
    raise RuntimeError(
        "No Telegram bot tokens configured. Set one or more TELEGRAM_BOT_TOKEN_* environment variables."
    )

# Dictionary to map currency buy to hyperlink
currency_hyperlinks = {
    "LUNA": "https://app.terraswap.io/swap?type=swap&from=ibc%2FB3504E092456BA618CC28AC671A71FB08C6CA0FD0BE7C8A5B5A3E2DD933CC9E4&to=uluna",
    "DINHEIROS": "https://app.terraswap.io/swap?type=swap&from=uluna&to=terra1spkm49wd9dqkranhrks4cupecl3rtgeqqljq3qrvrrts2ev2gw6sy5vz3k",
    "REIS": "https://coinhall.org/terra/terra1xwlsymfrdlkqj3anefmy6cv6g3tq36jkzgtmadq00e7kvxc30ykqu8j2qx",
    "ESCUDOS": "https://coinhall.org/terra/terra1xjv2pmf26yaz3wqft7caafgckdg4eflzsw56aqhdcjw58qx0v2mqux87t8",
    "AMG": "https://coinhall.org/terra/terra14etv2zm8p0d88qzaz7xkplgf8h8gf7pa5jfym7p2q6p5q7hufjgqc8j7v7",
    "ARK": "https://coinhall.org/terra/terra1vs6ywu3h37353a0mtjdjsv4w4cv3ejzlhplj8qdd5suhqrhdwn4qafymj3",
    "TRS": "https://coinhall.org/terra/terra1tn0mt9fy32p6z6xu52j5vm5wxh3aetc5nw242unrlymxtrr28qlssw092z",
    "ALEM": "https://coinhall.org/terra/terra10xuatumr0g345umf7qtn0svvy83k0wxmdyf698yrs9lkytyd6srs0g2vut",
    "PLASMA": "https://coinhall.org/terra/terra1qzu6nc3qq5c7ev4skn4tx8zxv3gjylkvrawpdn8zjpwr6pzslmjs07uf04",
    "DMT": "https://coinhall.org/terra/terra1pz24phpymvca78rxg4zwmdx8rsatnveyklk4mdccukvw7wegjfjsjjh07z",
    "DANU": "https://coinhall.org/terra/terra1z8r4k8r9xad049hctzcss2nek8cdugkxxmgg2q59g7dluf0qh7hsfmgfnk"
}

# Dictionary to map currency chart to hyperlink
currency_chart_hyperlinks = {
    "LUNA": "https://app.tfm.com/terra2/trade/analytics/tokens/uluna",
    "DINHEIROS": "https://app.tfm.com/terra2/trade/analytics/tokens/terra1spkm49wd9dqkranhrks4cupecl3rtgeqqljq3qrvrrts2ev2gw6sy5vz3k",
    "REIS": "https://app.tfm.com/terra2/trade/analytics/tokens/terra1sdglum2dt4f3fmq7jrt2phf2tegmnudc7qqqqujkpqcm9ujuxxkqakv5u8",
    "ESCUDOS": "https://app.tfm.com/terra2/trade/analytics/tokens/terra1qj5hs3e86qn4vm9dvtgtlkdp550r0rayk9wpay44mfw3gn3tr8nq5jw3dg",
    "AMG": "https://app.tfm.com/terra2/trade/analytics/tokens/terra1en42e2vsvtdsvrcqg5s5e5e4djejjaed6fxmvtpweg3tu33h6k5qkg9c40",
    "ARK": "https://app.tfm.com/terra2/trade/analytics/tokens/terra1ysd87nayjuelxj4wvp4wnp9as0mwszzkje6a9z6f3xx2903ghnsq4hm50y",
    "TRS": "https://app.tfm.com/terra2/trade/analytics/tokens/terra1swzpenwh39f8aa7qht34r05f8ew6k2vehvqt2aw4fjy0fgghhheqs9l6h7",
    "ALEM": "https://app.tfm.com/terra2/trade/analytics/tokens/terra1cmf8ytutcwrjrv08zskj9phuh46a3w3nkjax7en4hxezsrdr58lqvzy05q",
    "PLASMA": "https://app.tfm.com/terra2/trade/analytics/tokens/terra1mqs6mdx0ak7qvjzs6efhg65g4j5pzwpdkcgdsv5tpekln3qhggrq3qzvdp",
    "DMT": "https://app.tfm.com/terra2/trade/analytics/tokens/terra1xfkkgwxychgrnq0vcp82u32mecrzj8s64s03cxtmf46k6j2n2wssc7rzjf",
    "DANU": "https://app.tfm.com/terra2/trade/analytics/tokens/terra1vj68f2ntauaj5dfvy5z4tq4we3hsyg363k63js5sae2t7th9aacqan89sr"
}
def error_handler(update: Update, context: CallbackContext):
    """Handle errors occurred while handling updates."""
    # Log the error before we do anything else, so we can see it even if something breaks
    logging.error(msg="Exception while handling an update:", exc_info=context.error)

    # Now send the message to the developer chat
    developer_chat_id = -1002037828790 # Replace with your developer chat ID
    error_message = f"An error occurred while handling an update: {context.error}"
    context.bot.send_message(chat_id=developer_chat_id, text=error_message)

# Dictionary to store the last sent information for each currency
last_sent_info = {}

def sanitize_group_name(group_name):
    # Sanitize the group name to be used as a filename
    return re.sub(r'\W+', '_', group_name)

def get_currency_name(currency):
    # Remove the "$" sign if it exists
    currency = currency.lstrip("$")
    # Retrieve the currency name from CURRENCIES
    for curr in CURRENCIES:
        if currency.lower() in curr.lower():
            return curr
    # If the currency is not found, return None
    return None

def convert_suffix_to_number(value):
    """
    Convert a string with suffixes like 'b', 'm', 't', or 'tn' to a float.
    'b' = billion, 'm' = million, 't' = trillion, 'tn' = trillion
    """
    value = value.lower().strip()  # Ensure lowercase and strip whitespace

    # Handling cases like 'n/a', 'na', empty string, or None
    if value in ['n/a', 'na', '', None]:
        return 0  # Return 0 or any default value you prefer

    # Check for trillion, billion, or million suffixes
    if 'tn' in value:
        return float(value.replace('tn', '').replace(',', '').strip()) * 1e12  # Trillion
    elif 't' in value:
        return float(value.replace('t', '').replace(',', '').strip()) * 1e12  # Trillion
    elif 'b' in value:
        return float(value.replace('b', '').replace(',', '').strip()) * 1e9  # Billion
    elif 'm' in value:
        return float(value.replace('m', '').replace(',', '').strip()) * 1e6  # Million
    else:
        try:
            return float(value.replace(',', '').strip())  # No suffix, regular number
        except ValueError:
            raise ValueError(f"Invalid input: '{value}'. Unable to convert to number.")
            
# Create a dictionary with the currency names as keys and their total supply as values
currency_totals = {
    "dinheiros": 1000,
    "reis": 10000000,
    "escudos": 969000000000000,
    "alem": 1000000,
    "amg": 1000000000000,
    "ark": 1000000000000,
    "danu": 1000000000000,
    "plasma": 1000000000000,
    "dmt": 1000000000000,
    "trs": 1000000000000,
    "luna": 1186707049
}

# Function to set total supply based on the currency called
def set_totalsupply(currency):
    # Convert the currency name to lowercase for case-insensitive matching
    currency_lower = currency.lower()
    
    if currency_lower in currency_totals:
        totalsupply = currency_totals[currency_lower]
        return totalsupply
    else:
        return None  # Return None if currency not found

# Configure logging
logging.basicConfig(filename='message_log.log', level=logging.INFO)

# Function to set total supply based on the currency called
def set_totalsupply(currency):
    # Convert the currency name to lowercase for case-insensitive matching
    currency_lower = currency.lower()
    
    if currency_lower in currency_totals:
        totalsupply = currency_totals[currency_lower]
        return totalsupply
    else:
        return None  # Return None if currency not found

lock = threading.Lock()

# In-memory set for storing processed txids during the session
processed_txids_memory = {}

def save_price_dollar_and_percentage(currency1, currency2, price_dollar, percent_change_24):
    """Save the price_dollar and percent_change_24 to a file for the currency pair, removing data older than 24 hours."""
    pair = f"{currency1}_{currency2}".lower()  # Name the file with both currencies
    file_name = f"price_dollar_{pair}_24h.pkl"
    
    current_time = datetime.utcnow()
    
    # Try to load existing data from the file
    try:
        with open(file_name, 'rb') as f:
            data_list = pickle.load(f)
    except (FileNotFoundError, EOFError):
        data_list = []
    
    # Filter out data older than 24 hours
    valid_entries = [data for data in data_list if current_time - data.get("timestamp", current_time) <= timedelta(hours=24)]
    
    # Add the new entry to the valid entries
    new_data = {
        "price_dollar": price_dollar,
        "timestamp": current_time,
        "percent_change_24": percent_change_24
    }
    valid_entries.append(new_data)
    
    # Save the updated list back to the file
    with open(file_name, 'wb') as f:
        pickle.dump(valid_entries, f)
        f.flush()  # Ensure data is written to the disk

def load_price_dollar_24h_ago(currency1, currency2):
    """Load the price_dollar from the oldest timestamp within 24 hours for the currency pair."""
    pair = f"{currency1}_{currency2}".lower()  # Name the file with both currencies
    file_name = f"price_dollar_{pair}_24h.pkl"
    
    try:
        with open(file_name, 'rb') as f:
            data_list = pickle.load(f)
            
            current_time = datetime.utcnow()
            valid_entries = [data for data in data_list if current_time - data.get("timestamp", current_time) <= timedelta(hours=24)]
            
            # Sort by timestamp to find the oldest within 24 hours
            if valid_entries:
                oldest_entry = min(valid_entries, key=lambda x: x['timestamp'])
                return oldest_entry.get("price_dollar")
            else:
                return None
    except (FileNotFoundError, EOFError):
        return None

def calculate_percentage_change(current_price, price_24h_ago):
    """Calculate the percentage change."""
    try:
        # Convert current_price and price_24h_ago to float if they are strings
        current_price = float(current_price) if isinstance(current_price, str) else current_price
        price_24h_ago = float(price_24h_ago) if isinstance(price_24h_ago, str) else price_24h_ago

        if price_24h_ago == 0:
            return "0.00%"
        
        percentage_change = round(((current_price - price_24h_ago) / price_24h_ago) * 100, 2)

        # Check if the percentage is above +100% or below -100%
        if abs(percentage_change) >= 100:
            # Format with 1 decimal place
            if percentage_change > 0:
                return f"+{percentage_change:.1f}%"
            else:
                return f"{percentage_change:.1f}%"
        else:
            # Format with 2 decimal places for values within +/-100%
            if percentage_change > 0:
                return f"+{percentage_change:.2f}%"
            else:
                return f"{percentage_change:.2f}%"
    except (ValueError, TypeError, ZeroDivisionError):
        return "0.00%"
    
def format_marketcap_with_suffix(value):
    """
    Convert a large number into a string with suffixes like 'b', 'm', 'tn'.
    1 billion = 1e9, 1 million = 1e6, 1 trillion = 1e12
    """
    if value >= 1e12:
        return f"{value / 1e12:.2f}tn"  # Trillion
    elif value >= 1e9:
        return f"{value / 1e9:.2f}b"  # Billion
    elif value >= 1e6:
        return f"{value / 1e6:.2f}m"  # Million
    else:
        return f"{value:.2f}"  # Less than a million, no suffix
        
def format_amount(amount):
    if amount == 0:
        return "0"
    
    suffix = ""
    scaled_amount = amount
    
    # Determine the appropriate suffix based on the magnitude of the amount
    if amount >= 1e12:  # Trillion
        scaled_amount /= 1e12
        suffix = "tn"
    elif amount >= 1e9:  # Billion
        scaled_amount /= 1e9
        suffix = "b"
    elif amount >= 1e6:  # Million
        scaled_amount /= 1e6
        suffix = "m"
    
    if suffix:
        # For large numbers with suffixes, round to 2 decimal places
        scaled_amount = round(scaled_amount, 2)
        # Remove trailing zeros after decimal point
        if scaled_amount.is_integer():
            formatted = f"{int(scaled_amount)}{suffix}"
        else:
            formatted = f"{scaled_amount:.2f}".rstrip('0').rstrip('.') + suffix
    else:
        # For numbers without suffixes
        if amount < 1:  # Leading with '0', such as 0.00101 or 0.05
            # Convert the amount to a string with sufficient decimal places
            amount_str = f"{amount:.21f}"
            integer_part, decimal_part = amount_str.split('.')
            
            # Find the index of the first non-zero digit in the decimal part
            first_non_zero = None
            for idx, digit in enumerate(decimal_part):
                if digit != '0':
                    first_non_zero = idx
                    break
            
            if first_non_zero is None:
                formatted_decimal = ''  # All decimal digits are zero
            else:
                # Keep up to one digit after the first non-zero digit
                end_index = first_non_zero + 2
                formatted_decimal = decimal_part[:end_index].rstrip('0')
            
            # Combine integer part and formatted decimal part
            formatted = f"{integer_part}.{formatted_decimal}".rstrip('0').rstrip('.')
        else:
            # For numbers >= 1, ensure no trailing zeros for whole numbers
            formatted = f"{amount:.2f}".rstrip('0').rstrip('.') if amount % 1 != 0 else f"{int(amount)}"

    return formatted
    
def format_amount_dollar(amount):
    # Convert amount to float to ensure proper comparisons
    amount = float(amount)

    if amount == 0:
        return "0"

    suffix = ""
    scaled_amount = amount

    # Determine the appropriate suffix based on the magnitude of the amount
    if amount >= 1e12:  # Trillion
        scaled_amount /= 1e12
        suffix = "tn"
    elif amount >= 1e9:  # Billion
        scaled_amount /= 1e9
        suffix = "b"
    elif amount >= 1e6:  # Million
        scaled_amount /= 1e6
        suffix = "m"

    if suffix:
        # For large numbers with suffixes, round to 2 decimal places
        formatted = f"{scaled_amount:.2f}".rstrip('0').rstrip('.') + suffix
    else:
        # For numbers without suffixes
        if scaled_amount.is_integer():  # Whole number case
            formatted = f"{int(scaled_amount)}"  # Keep whole number without decimals
        else:  # Decimal case, always show 2 decimal places
            formatted = f"{scaled_amount:.2f}"

    return formatted

def format_amount_price_dollar(amount):
    # Convert amount to float to ensure proper comparisons
    amount = float(amount)

    if amount == 0:
        return "0"

    suffix = ""
    scaled_amount = amount

    # Determine the appropriate suffix based on the magnitude of the amount
    if amount >= 1e12:  # Trillion
        scaled_amount /= 1e12
        suffix = "tn"
    elif amount >= 1e9:  # Billion
        scaled_amount /= 1e9
        suffix = "b"
    elif amount >= 1e6:  # Million
        scaled_amount /= 1e6
        suffix = "m"

    if suffix:
        # For large numbers with suffixes, round to 2 decimal places
        scaled_amount = round(scaled_amount, 2)
        # Remove trailing zeros after decimal point
        if scaled_amount.is_integer() or scaled_amount == 1:  # Handle integer or value close to 1
            formatted = f"{int(scaled_amount)}{suffix}"
        else:
            formatted = f"{scaled_amount:.2f}".rstrip('0').rstrip('.') + suffix
    else:
        # For numbers without suffixes
        if 0 < amount < 1:  # Leading with '0', such as 0.00101 or 0.05
            # Convert the amount to a string with sufficient decimal places
            amount_str = f"{amount:.21f}"
            integer_part, decimal_part = amount_str.split('.')
            
            # Find the index of the first non-zero digit in the decimal part
            first_non_zero = None
            for idx, digit in enumerate(decimal_part):
                if digit != '0':
                    first_non_zero = idx
                    break
            
            if first_non_zero is None:
                formatted_decimal = ''  # All decimal digits are zero
            else:
                # Keep up to two digits after the first non-zero digit
                end_index = first_non_zero + 2
                formatted_decimal = decimal_part[:end_index].rstrip('0')
            
            # Combine integer part and formatted decimal part
            formatted = f"{integer_part}.{formatted_decimal}".rstrip('0').rstrip('.')
        else:
            # For numbers >= 1
            if scaled_amount.is_integer():  # Whole number case
                formatted = f"{int(scaled_amount)}"  # Show as an integer
            else:
                formatted = f"{scaled_amount:.2f}".rstrip('0').rstrip('.')  # Show with necessary decimals

    return formatted

def load_processed_transactions(group_name, currency):
    # Define the path for the pickle file based on group name and currency
    sanitized_group_name = re.sub(r'\W+', '_', group_name)
    pickle_file_path = f'processed_transactions_{sanitized_group_name}_{currency.lower()}.pkl'

    # Try to load existing data from the pickle file
    try:
        with open(pickle_file_path, 'rb') as file:
            return pickle.load(file)
    except (FileNotFoundError, EOFError, pickle.UnpicklingError):
        return {}  # Return an empty dictionary if no previous data is found or errors occur

def check_file_for_updates(update, context, currency):
    global last_sent_info, processed_txids_memory, processed_txids

    # Extract and sanitize the group name
    group_name = update.effective_chat.title if update and update.effective_chat else 'unknown_group'
    sanitized_group_name = sanitize_group_name(group_name)
    group_name = re.sub(r'\W+', '_', update.effective_chat.title)

    # Correct the exact naming convention for the pickle file as per your logic
    pickle_file_path = f'processed_transactions_{sanitized_group_name}_{currency.lower()}.pkl'

    # Log the current status to trace group names
    logging.info(f"Processing updates for group_name: '{group_name}' with file: {pickle_file_path}.")

    # Ensure processed_txids_memory is initialized for this group_name
    if group_name not in processed_txids_memory:
        logging.info(f"Initializing processed_txids_memory for group_name: '{group_name}'.")
        processed_txids_memory[group_name] = load_processed_transactions(sanitized_group_name, currency)

    # Access processed transactions safely using group_name
    try:
        if group_name in processed_txids_memory:
            for existing_txid, details in processed_txids_memory[group_name].items():
                # Your processing logic here
                pass
        else:
            logging.error(f"KeyError: Group name '{group_name}' not found in processed_txids_memory.")
            return  # Exit function gracefully if the group name is not found

    except KeyError:
        # Log an error to help debug the exact issue
        logging.error(f"KeyError: Group name '{group_name}' not found in processed_txids_memory.")
        return  # Exit function gracefully

    # Load the activation status for the current bot
    currency_activation_status = load_currency_activation_status()
    
    # Check if the currency is still activated for this bot
    if TOKEN in currency_activation_status and currency in currency_activation_status[TOKEN]:
        is_active = any(group['chat_id'] == update.effective_chat.id for group in currency_activation_status[TOKEN][currency]['groups'])
    else:
        is_active = False

    # If the currency is not active, exit the function early
    if not is_active:
        logging.info(f"Currency {currency} is not active. Exiting check for updates.")
        return  # Exit the function if the currency is not active

    # Continue with your logic as before, ensuring you use the correct file paths and formatting
    # File names for pool and non-pool data
    file_name_pool = f"webpage_content_{currency.lower()}_pool.txt"  # Pool transactions
    file_name = f"webpage_content_{currency.lower()}.txt"  # Non-pool (market cap, etc.)

    # Continue using sanitized_group_name consistently in the code
    threshodl_file_path = f"currency_threshodls_{sanitized_group_name}.pkl"  # Use sanitized group name
    currency_threshodls = load_threshodls(sanitized_group_name)  # Load threshodls for the group

    if not currency_threshodls:
        logging.info(f"No thresholds found for group '{sanitized_group_name}'.")

    # Define the path to the pickle file to track processed txid values
    pickle_file_path = f'processed_transactions_{sanitized_group_name}_{currency.lower()}.pkl'

    # Read lines from both pool and non-pool files
    pool_lines, non_pool_lines = [], []

    if os.path.exists(file_name_pool):
        with open(file_name_pool, "r") as pool_file:
            pool_lines = pool_file.readlines()

    if os.path.exists(file_name):
        with open(file_name, "r") as non_pool_file:
            non_pool_lines = non_pool_file.readlines()

    # Process the non-pool file for market cap, price in dollars, and 24-hour price change
    marketcap_backup, price_dollar_backup, percent_gain_24 = "N/A", "N/A", "N/A"
    marketcap_line_index = None
    price_dollar = "0.0"  # Handle errors or division by zero
    marketcap = "0.0"

    # Extract market cap and price dollar from non_pool file
    for j, line in enumerate(non_pool_lines):
        if "market cap" in line.lower():
            marketcap_line_index = j
            break

    if marketcap_line_index is not None and marketcap_line_index < len(non_pool_lines) - 1:
        marketcap_backup = non_pool_lines[marketcap_line_index + 1].strip()
        if marketcap == "FDV":
            marketcap_backup = non_pool_lines[marketcap_line_index + 2].strip()

    for line in non_pool_lines[:33]:
        if "$" in line:
            price_dollar_backup = line.strip()
            break


    # Extract 24-hour price change from non-pool file
    if os.path.exists(file_name):
        percent_gain_24 = 0.0  # Default value if no percentage is found
        for line in non_pool_lines[:24]:
            if "%" in line:
                percent_gain_24 = line.strip().replace('%', '')
                try:
                    percent_gain_24 = float(percent_gain_24)
                except ValueError:
                    percent_gain_24 = 0.0
                break  # Exit the loop once the percentage is found

    # Fallback if no valid percentage is found or the value is 0
    if percent_gain_24 == 0.0:
        if os.path.exists(file_name_pool):
            for j, line in enumerate(pool_lines):
                if "Price Change" in line:
                    if j + 2 < len(pool_lines) and "%" in pool_lines[j + 3]:
                        percent_gain_24 = pool_lines[j + 2].strip()
                        try:
                            percent_gain_24 = float(percent_gain_24.replace('%', ''))
                        except ValueError:
                            percent_gain_24 = 0.0  # Default to 0.0 if conversion fails
                    break

    # Process non-pool file for transactions
    for i in range(len(non_pool_lines)):  # Loop through the entire file, including the last line
        # Initialize info_list before any conditional logic
        info_list = []

        if i < len(non_pool_lines):  # Ensure we don't go out of range
            if re.search(r'\d+\s*(minutes)\s+ago', non_pool_lines[i]):#if re.search(r'\d+\s*(min|mins|hour|hours|day|days|month|months)\s+ago', non_pool_lines[i]):

                # Adjust end_index to prevent index overflow for the last transaction
                start_index = i + 1
                end_index = min(i + 12, len(non_pool_lines))  # Adjust to ensure it doesn't go beyond the last line

                relevant_lines = non_pool_lines[start_index:end_index]

                for line in relevant_lines:
                    match = re.search(r'\d+\s*(minutes)\s+ago', line)#match = re.search(r'\d+\s*(min|mins|hour|hours|day|days|month|months)\s+ago', line)
                    if match:
                        info_list.append(match.group(0))
                    else:
                        info_list.extend(line.split())

                # Ensure the extracted list has enough elements to avoid IndexError
                if len(info_list) < 11:
                    continue
            try:
                # Extract transaction details from non-pool file
                swaptype = info_list[0]
                currency1 = info_list[1].upper()
                currency2 = info_list[2].lstrip('/').upper()
                total_holdings = info_list[3]
                total_supply_absolute = info_list[4]
                currency1_amount = info_list[5]
                currency2_amount = info_list[6]
                trader = info_list[7]
                traderlink = info_list[8]
                txidlink = info_list[10]
                txid = txidlink.split('/')[-1]

                with lock:
                    # Check if the txid was processed in memory or file
                    already_processed = False
                    
                    # Check in memory
                    for existing_txid, details in processed_txids_memory[group_name].items():
                        if (details['txid'] == txid and
                            details['swaptype'] == swaptype and
                            details['currency1'] == currency1 and
                            details['currency2'] == currency2 and
                            details['currency1_amount'] == currency1_amount and
                            details['currency2_amount'] == currency2_amount):
                            
                            already_processed = True
                            break
                    
                    # If not found in memory, check in the pickle file
                    if not already_processed:
                        try:
                            with open(pickle_file_path, 'rb') as file:
                                processed_data = pickle.load(file)
                                for existing_txid, details in processed_data.items():
                                    if (details['txid'] == txid and
                                        details['swaptype'] == swaptype and
                                        details['currency1'] == currency1 and
                                        details['currency2'] == currency2 and
                                        details['currency1_amount'] == currency1_amount and
                                        details['currency2_amount'] == currency2_amount):
                                        
                                        already_processed = True
                                        break
                        except (FileNotFoundError, EOFError, pickle.UnpicklingError):
                            pass  # Handle the case where the pickle file doesn't exist or is corrupted

                    if not already_processed and txid not in processed_txids_memory[group_name]:
                        # Process only if it is a "BUY" transaction for the current currency
                        if swaptype.upper() == "BUY" and currency1.lower() == currency.lower() and convert_suffix_to_number(total_holdings) >= convert_suffix_to_number(currency1_amount):
                            # Now, move the entire try block here to handle the price and txid

                            try:
                                # Fetch the price of currency2 from the respective file
                                file_name_for_currency2 = f"webpage_content_{currency2.lower()}.txt"  # File for currency2

                                price_currency2 = 0.0  # Initialize default price in case it's not found

                                # Read the file and extract the price for currency2
                                if os.path.exists(file_name_for_currency2):
                                    with open(file_name_for_currency2, 'r') as file:
                                        non_pool_lines = file.readlines()
                                    for line in non_pool_lines[:33]:  # Limit the lines to search
                                        if "$" in line:
                                            price_currency2 = float(line.strip().replace('$', '').replace(',', '').strip())  # Extract the price
                                            break

                                # If no valid price is found, set a fallback price for currency2
                                if price_currency2 != 0.0:
                                    # Calculate price_dollar based on (currency2_amount_value * price_currency2) / currency1_amount_value
                                    currency2_amount_value = convert_suffix_to_number(currency2_amount)
                                    currency1_amount_value = convert_suffix_to_number(currency1_amount)

                                    if currency1_amount_value != 0:
                                        price_dollar = (currency2_amount_value * price_currency2) / currency1_amount_value
                                    else:
                                        price_dollar = 0.0  # Prevent division by zero
                                else:
                                    # Use the backups if price_currency2 is 0
                                    price_dollar = 0.0
                                    marketcap = 0.0

                            except (ValueError, ZeroDivisionError, FileNotFoundError) as e:
                                price_dollar = 0.0
                                marketcap = 0.0
                                
                            price_dollar = float(price_dollar)  # Final guarantee

                            # Load the price from 24 hours ago
                            price_24h_ago = load_price_dollar_24h_ago(currency1, currency2)

                            # Calculate the percentage change manually
                            percent_gain_24 = calculate_percentage_change(price_dollar, price_24h_ago)

                            # Save the current price_dollar and calculated percent_change_24
                            save_price_dollar_and_percentage(currency1, currency2, price_dollar, percent_gain_24)

                            # Continue with the rest of the original code
                            total_supply = float(currency_totals.get(currency.lower(), 0))
                            marketcap = price_dollar * total_supply

                            # Format price_dollar and marketcap for display
                            price_dollar = f"{price_dollar:.14f}".rstrip('0').rstrip('.')  # Format to 14 decimal places
                            marketcap = f"{marketcap:.2f}".rstrip('0').rstrip('.')  # Format marketcap

                            # Calculate the amount spent in dollars
                            try:
                                price_dollar_value = float(price_dollar.replace('$', '').replace(',', '').strip())
                            except (ValueError, AttributeError):
                                price_dollar_value = 0.0

                            try:
                                currency1_amount_value = convert_suffix_to_number(currency1_amount)
                            except (ValueError, TypeError):
                                currency1_amount_value = 0.0

                            amount_spent_dollar = price_dollar_value * currency1_amount_value

                            if amount_spent_dollar is None:
                                amount_spent_dollar = 0.0

                            # Get the group threshold for the currency
                            currency_key = f"${currency.upper()}"
                            group_threshodl = float(currency_threshodls.get(currency_key, 0))  # Convert to float

                            # Ensure amount_spent_dollar is also a float for comparison
                            amount_spent_dollar = float(amount_spent_dollar)
                            
                            try:
                                total_holdings_value = convert_suffix_to_number(total_holdings)
                            except (ValueError, TypeError):
                                total_holdings_value = 0.
                            
                            amount_hodl_dollar = price_dollar_value * total_holdings_value

                            if amount_hodl_dollar is None:
                                amount_hodl_dollar = 0.0

                            # Ensure amount_hodl_dollar is also a float for comparison
                            amount_hodl_dollar = float(amount_hodl_dollar)

                            # Ensure very small values for amount_hodl_dollar are represented as ~$0.01
                            if amount_hodl_dollar < 0.01:
                                amount_hodl_dollar_str = "~$0.01"
                            else:
                                amount_hodl_dollar_str = f"${format_amount_dollar(amount_hodl_dollar)}"

                            if amount_spent_dollar >= group_threshodl:
                                # Ensure very small values are represented as ~$0.01
                                if amount_spent_dollar < 0.01:
                                    amount_spent_dollar_str = "~$0.01"
                                else:
                                    amount_spent_dollar_str = f"${format_amount_dollar(amount_spent_dollar)}"

                                # Get total supply
                                totalsupply = set_totalsupply(currency)
                                totalsupply_formatted = format_marketcap_with_suffix(totalsupply) if totalsupply else "Unavailable"
                                
                                current_token = TOKEN  # Use the token that's currently running
                                
                                links = bot_links.get(current_token, {"telegram": "https://t.me/thewhitepearlamg", "website": "https://www.dioalmaprotocol.pt"})

                                formatted_price_dollar = format_amount_price_dollar(price_dollar)

                                # Convert total_holdings and total_supply_absolute_value to float for calculations
                                trader_holdings_value = convert_suffix_to_number(total_holdings)
                                total_supply_absolute_value = convert_suffix_to_number(total_supply_absolute)

                                # Calculate the percentage of trader's holdings relative to total supply
                                if total_supply_absolute_value > 0:
                                    holdings_percentage = (trader_holdings_value / total_supply_absolute_value) * 100
                                else:
                                    holdings_percentage = 0.0

                                # Format the trader's holdings with suffix
                                trader_holdings_str = format_marketcap_with_suffix(trader_holdings_value)  # Format with suffixes
                                holdings_percentage_str = f"{format_amount(holdings_percentage)}%"

                                # Format currency amounts
                                formatted_currency1_amount = format_amount(convert_suffix_to_number(currency1_amount))
                                formatted_currency2_amount = format_amount(convert_suffix_to_number(currency2_amount))
                                formatted_total_supply_absolute = format_amount(convert_suffix_to_number(total_supply_absolute))

                                # Combine message 
                                message = (f"⭐️NEW {currency1.upper()} BUY⭐️\n\n"
                                           f"Spent: <b>{formatted_currency2_amount} {currency2}</b>\n"
                                           f"Got: <b>{formatted_currency1_amount} {currency1} ({amount_spent_dollar_str})</b>\n"
                                           f"Hodlings: <b>{trader_holdings_str} ({holdings_percentage_str})\n({amount_hodl_dollar_str})</b>\n\n"                                           
                                           f"Buyer: <b><a href='{traderlink}'>{trader}</a></b> | <b><a href='{txidlink}'>txid</a></b>\n"
                                           f"💲Price: <b>${formatted_price_dollar}</b>\n"
                                           f"<b>📈24h Price change: {percent_gain_24}</b>\n"
                                           f"🏦Market Cap: <b>${format_marketcap_with_suffix(float(marketcap))}</b>\n\n"
                                           f"⭐️<b><a href='{links['telegram']}'>Telegram</a></b>⭐️ "
                                           f"⭐️<b><a href='{links['website']}'>Website</a></b>⭐️\n\n"
                                           f"Total supply: {formatted_total_supply_absolute} units.")

                                # Get the currency hyperlink and chart hyperlink
                                hyperlink = currency_hyperlinks.get(currency.upper(), "")
                                chart_hyperlink = currency_chart_hyperlinks.get(currency.upper(), "")

                                # Create InlineKeyboardButtons for SWAP and Chart
                                button_swap = InlineKeyboardButton("💰BUY💰", url=hyperlink)
                                button_chart = InlineKeyboardButton("📈CHART📈", url=chart_hyperlink)

                                # Arrange the buttons side by side
                                keyboard = [[button_swap, button_chart]]
                                markup = InlineKeyboardMarkup(keyboard)

                                try:
                                    group_name = re.sub(r'\W+', '', update.effective_chat.title)
                                    file_path = f'{group_name}_scheduled_jobs.pkl'
                                    if os.path.exists(file_path):
                                        group_name = re.sub(r'\W+', '_', update.effective_chat.title)
                                        with open(file_path, 'rb') as f:
                                            scheduled_jobs = pickle.load(f)
                                        activation_message_ids = scheduled_jobs.get(currency)
                                        if activation_message_ids is None:
                                           activation_message_ids = [None]  # Make it a list with None
                                        elif isinstance(activation_message_ids, int):
                                           activation_message_ids = [activation_message_ids]  # Make it a list if it's an int
                                        for activation_message_id in activation_message_ids:
                                            # Check activation status just before sending the video
                                            currency_activation_status = load_currency_activation_status()
                                            if TOKEN in currency_activation_status and currency in currency_activation_status[TOKEN]:
                                                is_active = any(group['chat_id'] == update.effective_chat.id for group in currency_activation_status[TOKEN][currency]['groups'])
                                            else:
                                                is_active = False
                                            
                                            if not is_active:
                                                logging.info(f"Currency {currency} is no longer active. Skipping video send.")
                                                continue  # Skip this iteration if not active
                                            
                                            # Check if the transaction has already been processed
                                            already_processed = False
                                            for existing_txid, details in processed_txids_memory[group_name].items():
                                                if (details['txid'] == txid and
                                                    details['swaptype'] == swaptype and
                                                    details['currency1'] == currency1 and
                                                    details['currency2'] == currency2 and
                                                    details['currency1_amount'] == currency1_amount and
                                                    details['currency2_amount'] == currency2_amount):
                                                    already_processed = True
                                                    break
                                            
                                            if already_processed:
                                                logging.info(f"Transaction {txid} has already been processed. Skipping.")
                                                continue  # Skip if already processed
                                            
                                            if activation_message_id is None:
                                               with open(f'{currency.lower()}_new_buy.mp4', 'rb') as video_file:
                                                   context.bot.send_video(chat_id=update.effective_chat.id, video=video_file, caption=message, parse_mode='HTML', reply_markup=markup)
                                                   time.sleep(1)
                                                   # After sending the message, add the complete transaction details to the processed transactions set and file
                                                   transaction_details = {
                                                       "txid": txid,
                                                       "swaptype": swaptype,
                                                       "currency1": currency1,
                                                       "currency2": currency2,
                                                       "currency1_amount": currency1_amount,
                                                       "currency2_amount": currency2_amount,
                                                       "trader": trader,
                                                       "traderlink": traderlink,
                                                       "txidlink": txidlink
                                                   }
                                                   processed_txids_memory[group_name][txid] = transaction_details

                                                   with open(pickle_file_path, 'wb') as f:
                                                       pickle.dump(processed_txids_memory[group_name], f)
                                                       f.flush()  # Ensure data is written to the disk
                                            else:
                                               with open(f'{currency.lower()}_new_buy.mp4', 'rb') as video_file:
                                                   context.bot.send_video(chat_id=update.effective_chat.id, reply_to_message_id=activation_message_id, video=video_file, caption=message, parse_mode='HTML', reply_markup=markup)
                                                   time.sleep(1)
                                                   # After sending the message, add the complete transaction details to the processed transactions set and file
                                                   transaction_details = {
                                                       "txid": txid,
                                                       "swaptype": swaptype,
                                                       "currency1": currency1,
                                                       "currency2": currency2,
                                                       "currency1_amount": currency1_amount,
                                                       "currency2_amount": currency2_amount,
                                                       "trader": trader,
                                                       "traderlink": traderlink,
                                                       "txidlink": txidlink
                                                   }
                                                   processed_txids_memory[group_name][txid] = transaction_details

                                                   with open(pickle_file_path, 'wb') as f:
                                                       pickle.dump(processed_txids_memory[group_name], f)
                                                       f.flush()  # Ensure data is written to the disk
                                    else:
                                        group_name = re.sub(r'\W+', '_', update.effective_chat.title)
                                        # Check if the transaction has already been processed
                                        already_processed = False
                                        for existing_txid, details in processed_txids_memory[group_name].items():
                                            if (details['txid'] == txid and
                                                details['swaptype'] == swaptype and
                                                details['currency1'] == currency1 and
                                                details['currency2'] == currency2 and
                                                details['currency1_amount'] == currency1_amount and
                                                details['currency2_amount'] == currency2_amount):
                                                already_processed = True
                                                break
                                        
                                        if already_processed:
                                            logging.info(f"Transaction {txid} has already been processed. Skipping.")
                                            continue  # Skip if already processed
                                        
                                        with open(f'{currency.lower()}_new_buy.mp4', 'rb') as video_file:
                                            context.bot.send_video(chat_id=update.effective_chat.id, video=video_file, caption=message, parse_mode='HTML', reply_markup=markup)
                                            time.sleep(1)
                                            # After sending the message, add the complete transaction details to the processed transactions set and file
                                            transaction_details = {
                                                "txid": txid,
                                                "swaptype": swaptype,
                                                "currency1": currency1,
                                                "currency2": currency2,
                                                "currency1_amount": currency1_amount,
                                                "currency2_amount": currency2_amount,
                                                "trader": trader,
                                                "traderlink": traderlink,
                                                "txidlink": txidlink
                                            }
                                            processed_txids_memory[group_name][txid] = transaction_details

                                            with open(pickle_file_path, 'wb') as f:
                                                pickle.dump(processed_txids_memory[group_name], f)
                                                f.flush()  # Ensure data is written to the disk
                                            
                                except RetryAfter as e:
                                    pass  
                            else:
                                pass
                        else:
                            pass

            except IndexError:
                continue


    # Process pool file for transactions
    for i in range(len(pool_lines)):  # Loop through the entire file, including the last line
        # Initialize info_list before any conditional logic
        info_list = []
        group_name = re.sub(r'\W+', '_', update.effective_chat.title)
        
        if i < len(pool_lines):  # Ensure we don't go out of range
            if re.search(r'\d+\s*(minutes)\s+ago', pool_lines[i]):#if re.search(r'\d+\s*(min|mins|hour|hours|day|days|month|months)\s+ago', pool_lines[i]):

                # Adjust end_index to prevent index overflow for the last transaction
                start_index = i + 1
                end_index = min(i + 12, len(pool_lines))  # Adjust to ensure it doesn't go beyond the last line

                relevant_lines = pool_lines[start_index:end_index]

                for line in relevant_lines:
                    match = re.search(r'\d+\s*(minutes)\s+ago', line)#match = re.search(r'\d+\s*(min|mins|hour|hours|day|days|month|months)\s+ago', line)
                    if match:
                        info_list.append(match.group(0))
                    else:
                        info_list.extend(line.split())

                # Ensure the extracted list has enough elements to avoid IndexError
                if len(info_list) < 11:
                    continue
            try:
                # Extract transaction details from non-pool file
                swaptype = info_list[0]
                currency1 = info_list[1].upper()
                currency2 = info_list[2].lstrip('/').upper()
                total_holdings = info_list[3]
                total_supply_absolute = info_list[4]
                currency1_amount = info_list[5]
                currency2_amount = info_list[6]
                trader = info_list[7]
                traderlink = info_list[8]
                txidlink = info_list[10]
                txid = txidlink.split('/')[-1]

                with lock:
                    # Check if the txid was processed in memory or file
                    already_processed = False
                    
                    # Check in memory
                    for existing_txid, details in processed_txids_memory[group_name].items():
                        if (details['txid'] == txid and
                            details['swaptype'] == swaptype and
                            details['currency1'] == currency1 and
                            details['currency2'] == currency2 and
                            details['currency1_amount'] == currency1_amount and
                            details['currency2_amount'] == currency2_amount):
                            
                            already_processed = True
                            break
                    
                    # If not found in memory, check in the pickle file
                    if not already_processed:
                        try:
                            with open(pickle_file_path, 'rb') as file:
                                processed_data = pickle.load(file)
                                for existing_txid, details in processed_data.items():
                                    if (details['txid'] == txid and
                                        details['swaptype'] == swaptype and
                                        details['currency1'] == currency1 and
                                        details['currency2'] == currency2 and
                                        details['currency1_amount'] == currency1_amount and
                                        details['currency2_amount'] == currency2_amount):
                                        
                                        already_processed = True
                                        break
                        except (FileNotFoundError, EOFError, pickle.UnpicklingError):
                            pass  # Handle the case where the pickle file doesn't exist or is corrupted


                    if not already_processed and txid not in processed_txids_memory[group_name]:
                        # Process only if it is a "BUY" transaction for the current currency
                        if swaptype.upper() == "BUY" and currency1.lower() == currency.lower():
                            # Now, move the entire try block here to handle the price and txid
                            try:
                                # Fetch the price of currency2 from the respective file
                                file_name_for_currency2 = f"webpage_content_{currency2.lower()}_pool.txt"  # File for currency2

                                price_currency2 = 0.0  # Initialize default price in case it's not found

                                # Read the file and extract the price for currency2
                                if os.path.exists(file_name_for_currency2):
                                    with open(file_name_for_currency2, 'r') as file:
                                        non_pool_lines = file.readlines()
                                    for line in non_pool_lines[:33]:  # Limit the lines to search
                                        if "$" in line:
                                            price_currency2 = float(line.strip().replace('$', '').replace(',', '').strip())  # Extract the price
                                            break

                                # If no valid price is found, set a fallback price for currency2
                                if price_currency2 != 0.0:
                                    # Calculate price_dollar based on (currency2_amount_value * price_currency2) / currency1_amount_value
                                    currency2_amount_value = convert_suffix_to_number(currency2_amount)
                                    currency1_amount_value = convert_suffix_to_number(currency1_amount)

                                    if currency1_amount_value != 0:
                                        price_dollar = (currency2_amount_value * price_currency2) / currency1_amount_value
                                    else:
                                        price_dollar = 0.0  # Prevent division by zero
                                else:
                                    # Use the backups if price_currency2 is 0
                                    price_dollar = 0.0
                                    marketcap = 0.0

                            except (ValueError, ZeroDivisionError, FileNotFoundError) as e:
                                price_dollar = 0.0
                                marketcap = 0.0
                                
                            price_dollar = float(price_dollar)  # Final guarantee

                            # Load the price from 24 hours ago
                            price_24h_ago = load_price_dollar_24h_ago(currency1, currency2)

                            # Calculate the percentage change manually
                            percent_gain_24 = calculate_percentage_change(price_dollar, price_24h_ago)

                            # Save the current price_dollar and calculated percent_change_24
                            save_price_dollar_and_percentage(currency1, currency2, price_dollar, percent_gain_24)

                            # Continue with the rest of the original code
                            total_supply = float(currency_totals.get(currency.lower(), 0))
                            marketcap = price_dollar * total_supply

                            # Format price_dollar and marketcap for display
                            price_dollar = f"{price_dollar:.14f}".rstrip('0').rstrip('.')  # Format to 14 decimal places
                            marketcap = f"{marketcap:.2f}".rstrip('0').rstrip('.')  # Format marketcap

                            # Calculate the amount spent in dollars
                            try:
                                price_dollar_value = float(price_dollar.replace('$', '').replace(',', '').strip())
                            except (ValueError, AttributeError):
                                price_dollar_value = 0.0

                            try:
                                currency1_amount_value = convert_suffix_to_number(currency1_amount)
                            except (ValueError, TypeError):
                                currency1_amount_value = 0.0

                            amount_spent_dollar = price_dollar_value * currency1_amount_value

                            if amount_spent_dollar is None:
                                amount_spent_dollar = 0.0

                            # Get the group threshold for the currency
                            currency_key = f"${currency.upper()}"
                            group_threshodl = float(currency_threshodls.get(currency_key, 0))  # Convert to float

                            # Ensure amount_spent_dollar is also a float for comparison
                            amount_spent_dollar = float(amount_spent_dollar)

                            if amount_spent_dollar >= group_threshodl:
                            
                                # Ensure very small values are represented as ~$0.01
                                if amount_spent_dollar < 0.01:
                                    amount_spent_dollar_str = "~$0.01"
                                else:
                                    amount_spent_dollar_str = f"${format_amount_dollar(amount_spent_dollar)}"

                                # Get total supply
                                totalsupply = set_totalsupply(currency)
                                totalsupply_formatted = format_marketcap_with_suffix(totalsupply) if totalsupply else "Unavailable"
                                
                                current_token = TOKEN  # Use the token that's currently running
                                
                                links = bot_links.get(current_token, {"telegram": "https://t.me/thewhitepearlamg", "website": "https://www.dioalmaprotocol.pt"})

                                formatted_price_dollar = format_amount_price_dollar(price_dollar)
                                
                                # Format currency amounts
                                formatted_currency1_amount = format_amount(convert_suffix_to_number(currency1_amount))
                                formatted_currency2_amount = format_amount(convert_suffix_to_number(currency2_amount))
                                formatted_total_supply =  format_amount(convert_suffix_to_number(str(totalsupply)))

                                # Combine message
                                message = (f"⭐️NEW {currency1.upper()} BUY⭐️\n\n"
                                           f"Spent: <b>{formatted_currency2_amount} {currency2}</b>\n"
                                           f"Got: <b>{formatted_currency1_amount} {currency1} ({amount_spent_dollar_str})</b>\n"
                                           f"Buyer: <b><a href='{traderlink}'>{trader}</a></b> | <b><a href='{txidlink}'>txid</a></b>\n\n"
                                           f"💲Price: <b>${formatted_price_dollar}</b>\n"
                                           f"<b>📈24h Price change: {percent_gain_24}</b>\n"
                                           f"🏦Market Cap: <b>${format_marketcap_with_suffix(float(marketcap))}</b>\n\n"
                                           f"⭐️<b><a href='{links['telegram']}'>Telegram</a></b>⭐️ "
                                           f"⭐️<b><a href='{links['website']}'>Website</a></b>⭐️\n\n"
                                           f"Total supply: {formatted_total_supply} units.")

                                # Get the currency hyperlink and chart hyperlink
                                hyperlink = currency_hyperlinks.get(currency.upper(), "")
                                chart_hyperlink = currency_chart_hyperlinks.get(currency.upper(), "")

                                button_swap = InlineKeyboardButton("💰BUY💰", url=hyperlink)
                                button_chart = InlineKeyboardButton("📈CHART📈", url=chart_hyperlink)

                                keyboard = [[button_swap, button_chart]]
                                markup = InlineKeyboardMarkup(keyboard)
                                
                                try:
                                    group_name = re.sub(r'\W+', '', update.effective_chat.title)
                                    file_path = f'{group_name}_scheduled_jobs.pkl'
                                    if os.path.exists(file_path):
                                        group_name = re.sub(r'\W+', '_', update.effective_chat.title)
                                        with open(file_path, 'rb') as f:
                                            scheduled_jobs = pickle.load(f)
                                        activation_message_ids = scheduled_jobs.get(currency)
                                        if activation_message_ids is None:
                                           activation_message_ids = [None]  # Make it a list with None
                                        elif isinstance(activation_message_ids, int):
                                           activation_message_ids = [activation_message_ids]  # Make it a list if it's an int
                                        for activation_message_id in activation_message_ids:
                                            # Check activation status just before sending the video
                                            currency_activation_status = load_currency_activation_status()
                                            if TOKEN in currency_activation_status and currency in currency_activation_status[TOKEN]:
                                                is_active = any(group['chat_id'] == update.effective_chat.id for group in currency_activation_status[TOKEN][currency]['groups'])
                                            else:
                                                is_active = False
                                            
                                            if not is_active:
                                                logging.info(f"Currency {currency} is no longer active. Skipping video send.")
                                                continue  # Skip this iteration if not active
                                            
                                            # Check if the transaction has already been processed
                                            already_processed = False
                                            for existing_txid, details in processed_txids_memory[group_name].items():
                                                if (details['txid'] == txid and
                                                    details['swaptype'] == swaptype and
                                                    details['currency1'] == currency1 and
                                                    details['currency2'] == currency2 and
                                                    details['currency1_amount'] == currency1_amount and
                                                    details['currency2_amount'] == currency2_amount):
                                                    already_processed = True
                                                    break
                                            
                                            if already_processed:
                                                logging.info(f"Transaction {txid} has already been processed. Skipping.")
                                                continue  # Skip if already processed
                                            
                                            if activation_message_id is None:
                                               with open(f'{currency.lower()}_new_buy.mp4', 'rb') as video_file:
                                                   context.bot.send_video(chat_id=update.effective_chat.id, video=video_file, caption=message, parse_mode='HTML', reply_markup=markup)
                                                   time.sleep(1)
                                                   # After sending the message, add the complete transaction details to the processed transactions set and file
                                                   transaction_details = {
                                                       "txid": txid,
                                                       "swaptype": swaptype,
                                                       "currency1": currency1,
                                                       "currency2": currency2,
                                                       "currency1_amount": currency1_amount,
                                                       "currency2_amount": currency2_amount,
                                                       "trader": trader,
                                                       "traderlink": traderlink,
                                                       "txidlink": txidlink
                                                   }
                                                   processed_txids_memory[group_name][txid] = transaction_details

                                                   with open(pickle_file_path, 'wb') as f:
                                                       pickle.dump(processed_txids_memory[group_name], f)
                                                       f.flush()  # Ensure data is written to the disk
                                            else:
                                               with open(f'{currency.lower()}_new_buy.mp4', 'rb') as video_file:
                                                   context.bot.send_video(chat_id=update.effective_chat.id, reply_to_message_id=activation_message_id, video=video_file, caption=message, parse_mode='HTML', reply_markup=markup)
                                                   time.sleep(1)
                                                   # After sending the message, add the complete transaction details to the processed transactions set and file
                                                   transaction_details = {
                                                       "txid": txid,
                                                       "swaptype": swaptype,
                                                       "currency1": currency1,
                                                       "currency2": currency2,
                                                       "currency1_amount": currency1_amount,
                                                       "currency2_amount": currency2_amount,
                                                       "trader": trader,
                                                       "traderlink": traderlink,
                                                       "txidlink": txidlink
                                                   }
                                                   processed_txids_memory[group_name][txid] = transaction_details

                                                   with open(pickle_file_path, 'wb') as f:
                                                       pickle.dump(processed_txids_memory[group_name], f)
                                                       f.flush()  # Ensure data is written to the disk
                                    else:
                                        group_name = re.sub(r'\W+', '_', update.effective_chat.title)
                                        # Check if the transaction has already been processed
                                        already_processed = False
                                        for existing_txid, details in processed_txids_memory[group_name].items():
                                            if (details['txid'] == txid and
                                                details['swaptype'] == swaptype and
                                                details['currency1'] == currency1 and
                                                details['currency2'] == currency2 and
                                                details['currency1_amount'] == currency1_amount and
                                                details['currency2_amount'] == currency2_amount):
                                                already_processed = True
                                                break
                                        
                                        if already_processed:
                                            logging.info(f"Transaction {txid} has already been processed. Skipping.")
                                            continue  # Skip if already processed
                                        
                                        with open(f'{currency.lower()}_new_buy.mp4', 'rb') as video_file:
                                            context.bot.send_video(chat_id=update.effective_chat.id, video=video_file, caption=message, parse_mode='HTML', reply_markup=markup)
                                            time.sleep(1)
                                            # After sending the message, add the complete transaction details to the processed transactions set and file
                                            transaction_details = {
                                                "txid": txid,
                                                "swaptype": swaptype,
                                                "currency1": currency1,
                                                "currency2": currency2,
                                                "currency1_amount": currency1_amount,
                                                "currency2_amount": currency2_amount,
                                                "trader": trader,
                                                "traderlink": traderlink,
                                                "txidlink": txidlink
                                            }
                                            processed_txids_memory[group_name][txid] = transaction_details

                                            with open(pickle_file_path, 'wb') as f:
                                                pickle.dump(processed_txids_memory[group_name], f)
                                                f.flush()  # Ensure data is written to the disk
                                            
                                except RetryAfter as e:
                                    pass  
                            else:
                                pass
                        else:
                            pass

            except IndexError:
                continue


def create_menu_options(currency):
    try:
        # Ensure valid currency format
        activation_status = currency_activation_status.get(currency, False)
        # Always return a list of InlineKeyboardButton, ensure valid callback_data is passed as a string
        return [
            InlineKeyboardButton(f"Activate {currency}", callback_data=f"activate_{currency}"),
            InlineKeyboardButton(f"Deactivate {currency}", callback_data=f"deactivate_{currency}")
        ]
    except Exception as e:
        return []  # Return empty list in case of an error

# Dictionary to store scheduled jobs for each currency
scheduled_jobs = {}
scheduled_job = {}

# Function to activate the buy bot for a specific currency
def activate_currency_buy_bot(update, context, currency):
    global currency_activation_status
    
    # Use the bot token as an identifier
    bot_token = TOKEN
    
    # Get the chat ID and group name
    chat_id = update.effective_chat.id
    group_name = update.effective_chat.title

    # Check if the activation is being done through a callback query
    if update.callback_query:
        query = update.callback_query
        query.answer()
        context.bot.send_message(chat_id=chat_id, text=f"{currency} buy alerts activated.")
    else:
        update.message.reply_text(f"{currency} buy alerts activated.")

    # Ensure the bot token exists in the activation status
    if bot_token not in currency_activation_status:
        currency_activation_status[bot_token] = {}

    # Activate the currency for this specific bot
    if currency not in currency_activation_status[bot_token]:
        currency_activation_status[bot_token][currency] = {'groups': []}
    
    # Update or add the group info
    group_exists = False
    for group in currency_activation_status[bot_token][currency]['groups']:
        if group['chat_id'] == chat_id:
            group_exists = True
            break

    if not group_exists:
        currency_activation_status[bot_token][currency]['groups'].append({
            'chat_id': chat_id,
            'group_name': group_name,
            'activation_message_ids': []  # You can store specific message IDs if needed
        })

    # Save the updated activation status to the file
    save_currency_activation_status(currency_activation_status)
    
    # Define the job function for checking file updates
    def job_function(context):
        check_file_for_updates(update, context, currency)

    # Schedule the job to check for updates in the file every CHECK_INTERVAL seconds
    job = context.job_queue.run_repeating(job_function, interval=CHECK_INTERVAL, first=0)
    
    # Store the job reference in the global scheduled_job dictionary
    scheduled_job[currency] = job

def deactivate_currency_buy_bot(update, context, currency):
    global currency_activation_status
    
    bot_token = TOKEN  # Use the bot token as an identifier
    currency_upper = currency.upper()
    chat_id = update.effective_chat.id
    group_name = update.effective_chat.title

    # Load the activation status
    currency_activation_status = load_currency_activation_status()

    # Check if the currency is in the status file for this bot
    if bot_token in currency_activation_status and currency_upper in currency_activation_status[bot_token]:
        # Find and remove the group information from the currency's list of groups
        group_info_to_remove = None
        for group_info in currency_activation_status[bot_token][currency_upper]["groups"]:
            if group_info["chat_id"] == chat_id:
                group_info_to_remove = group_info
                break

        if group_info_to_remove:
            currency_activation_status[bot_token][currency_upper]["groups"].remove(group_info_to_remove)
            
            # If no more groups are associated with this currency, deactivate it entirely
            if not currency_activation_status[bot_token][currency_upper]["groups"]:
                del currency_activation_status[bot_token][currency_upper]
                
                # Remove the bot token entry if no currencies are active
                if not currency_activation_status[bot_token]:
                    del currency_activation_status[bot_token]
                    
            save_currency_activation_status(currency_activation_status)

            # If the currency is still in the `scheduled_job`, remove the scheduled job
            if currency_upper in scheduled_job:
                job = scheduled_job[currency_upper]
                job.schedule_removal()
                del scheduled_job[currency_upper]

            # Notify the user depending on how the request was made
            if update.callback_query:
                query = update.callback_query
                query.answer(text=f"{currency_upper} buy bot deactivated in this group.", show_alert=True)
            else:
                update.message.reply_text(f"{currency_upper} buy bot deactivated in this group.")
        else:
            # Handle the case where no active bot was found for the group
            if update.callback_query:
                update.callback_query.answer(text=f"No active buy bot found for {currency_upper} in this group.", show_alert=True)
            else:
                update.message.reply_text(f"No active buy bot found for {currency_upper} in this group.")
    else:
        # Handle the case where no active bot was found for the currency
        if update.callback_query:
            update.callback_query.answer(text=f"No active buy bot found for {currency_upper}.", show_alert=True)
        else:
            update.message.reply_text(f"No active buy bot found for {currency_upper}.")

def check_currency_activation_status(update, context, currency):
    global currency_activation_status

    # Check if the currency is in the dictionary
    if currency in currency_activation_status:
        # Retrieve the activation status
        activation_status = currency_activation_status[currency]
    else:
        # Default to False if the currency is not in the dictionary
        activation_status = False

    # Determine the message to be displayed based on the activation status
    if activation_status:
        message = f"Buy bot for {currency} is currently activated."
    else:
        message = f"Buy bot for {currency} is currently deactivated."

    # Send the message to the user
    update.message.reply_text(message)

def configure_currency_buy_bot(update, context, currency):
    query = update.callback_query
    # Ensure that the callback data is valid before using it
    if "_" in query.data:
        currency = query.data.split("_")[1].capitalize()
        action = "activated" if query.data.startswith("activate") else "deactivated"
        currency = currency.lstrip("$").upper()  # Ensure correct format
        
        if query.data.startswith("activate"):
            activate_currency_buy_bot(update, context, currency)
        else:
            deactivate_currency_buy_bot(update, context, currency)
    else:
        # Handle cases where the callback data is not in the expected format
        pass
        
    # Remove the "$" sign if it exists
    currency = currency.lstrip("$")
    
    # Convert currency to uppercase
    currency_upper = currency.upper()

    if query.data.startswith("activate"):
        # Construct the message to be displayed to the user
        message = f"Buy for {currency_upper} activated."
        # Edit the message that contained the inline keyboard
        query.edit_message_text(text=message)
        activate_currency_buy_bot(update, context, currency_upper)
    else:
        # Construct the message to be displayed to the user
        message = f"Buy for {currency_upper} deactivated."
        # Edit the message that contained the inline keyboard
        query.edit_message_text(text=message)
        deactivate_currency_buy_bot(update, context, currency_upper)
        
# Helper function to save the welcome messages to a file
def save_welcome_messages(welcome_messages):
    try:
        with open(WELCOME_MESSAGES_FILE, "wb") as file:
            pickle.dump(welcome_messages, file)
        logging.info("Welcome messages saved successfully.")
    except Exception as e:
        logging.error(f"Error saving welcome messages: {e}")

# Helper function to load the welcome messages from a file
def load_welcome_messages():
    try:
        with open(WELCOME_MESSAGES_FILE, "rb") as file:
            return pickle.load(file)
    except FileNotFoundError:
        logging.info("Welcome messages file not found, returning empty dictionary.")
        return {}

def save_scheduled_jobs(currency_upper, chat_id, group_name, activation_message_id):
    sanitized_group_name = sanitize_group_name(group_name)
    file_path = f'{sanitized_group_name}_scheduled_jobs.pkl'
    
    # Load existing scheduled jobs
    if os.path.exists(file_path):
        with open(file_path, 'rb') as f:
            existing_data = pickle.load(f)
    else:
        existing_data = {}

    if currency_upper in existing_data:
        if isinstance(existing_data[currency_upper], list):
            if activation_message_id not in existing_data[currency_upper]:
                existing_data[currency_upper].append(activation_message_id)
        else:
            if existing_data[currency_upper] != activation_message_id:
                existing_data[currency_upper] = [existing_data[currency_upper], activation_message_id]
    else:
        existing_data[currency_upper] = [activation_message_id]

    # Save the updated dictionary back to the file
    with open(file_path, 'wb') as f:
        pickle.dump(existing_data, f)
        
def save_currency_activation_status(activation_status):
    try:
        with open(CURRENCY_ACTIVATION_FILE, "wb") as file:
            pickle.dump(activation_status, file, protocol=pickle.HIGHEST_PROTOCOL)
            file.flush()
            os.fsync(file.fileno())  # Ensure all data is written to disk
    except (pickle.PickleError, IOError) as e:
        logging.error(f"Error saving currency activation status: {e}")

def load_currency_activation_status():
    try:
        with open(CURRENCY_ACTIVATION_FILE, "rb") as file:
            return pickle.load(file)
    except (FileNotFoundError, EOFError, pickle.UnpicklingError) as e:
        logging.error(f"Error loading currency activation status: {e}")
        return {}

def load_scheduled_jobs(group_name):
    sanitized_group_name = sanitize_group_name(group_name)
    file_path = f'{sanitized_group_name}_scheduled_jobs.pkl'
    if os.path.exists(file_path):
        with open(file_path, 'rb') as f:
            return pickle.load(f)
    return None

# Implement a new function to handle checking status
def check_status(update, context):
    query = update.callback_query
    currency = query.data.split("_")[1].capitalize()
    group_id = str(update.effective_chat.id)
    
    # Load the activation status from file
    currency_activation_status = load_currency_activation_status()
    
    # Check if the group is in the dictionary
    if group_id in currency_activation_status and currency_activation_status[group_id].get(currency, False):
    # Perform some action when group_id is in the dictionary and the value of currency is True
         # Retrieve the message for the currency in the group
        message = "Currency active."
    else:
        # Default to "Currency not found." if the group or currency is not in the dictionary
        message = "Currency not active."
    
    # Send the message
    query.answer(text=message)

# Define the global variable currency_activation_status
currency_activation_status = load_currency_activation_status()

def configure_buy_bot(update, context):
    global previous_menu
    previous_menu = "main_menu"
    
    # Generate menu options correctly as a list of lists
    menu_options = [create_menu_options(currency) for currency in CURRENCIES]
    
    # Keep the menu structure intact (list of lists) rather than flattening
    menu_options.append([InlineKeyboardButton("Configure Minimum Price Alert", callback_data="configure_threshodl_menu")])
    menu_options.append([InlineKeyboardButton("Back", callback_data="back_to_previous_menu")])
    
    # Create the InlineKeyboardMarkup with a proper list of lists structure
    reply_markup = InlineKeyboardMarkup(menu_options)

    # Now send the message with the menu
    update.callback_query.message.reply_text("Choose a currency to configure the buy bot or define threshodl:", reply_markup=reply_markup)

# Load GM notification status from file
def load_gm_notification_status():
    try:
        with open(GM_NOTIFICATION_FILE, "rb") as file:
            return pickle.load(file)
    except FileNotFoundError:
        return {}

# Save GM notification status to file
def save_gm_notification_status(status):
    with open(GM_NOTIFICATION_FILE, "wb") as file:
        pickle.dump(status, file)

# Dictionary to store custom welcome messages for each chat
custom_welcome_messages = load_welcome_messages()

# Dictionary to store GM notification status for each chat
gm_notification_enabled = load_gm_notification_status()

# Function to handle new members joining the group
def new_chat_members(update, context):
    """Handle new members joining the group."""
    group_name = update.effective_chat.title
    new_members = ", ".join([member.username or member.first_name for member in update.message.new_chat_members])
    chat_id = update.effective_chat.id
    global last_activity_time  # Access the global variable
    # Check if the event occurred after the last activity time
    if update.message.date.timestamp() > last_activity_time:
        chat_id = update.effective_chat.id
        new_members = update.message.new_chat_members

        # Check if welcome messages are enabled
        if chat_id in custom_welcome_messages:
            welcome_message = custom_welcome_messages[chat_id]
            # Send welcome message to new members only if welcome messages are enabled
            for member in new_members:
                user_username = member.username if member.username else member.first_name
                update.message.reply_text(f"Welcome to {group_name}, @{user_username}, {welcome_message}.")
        else:
            # Welcome messages are disabled, send no message
            return  # Exit the function if welcome messages are disabled

def handle_messages(update, context):
    # Log received message for debugging purposes
    if update.message:
        logging.info(f"Received message in chat {update.effective_chat.id} from user {update.message.from_user.id}: {update.message.text}")

        # Check if waiting for a custom welcome message
        if context.chat_data.get('waiting_for_welcome_message', False):
            chat_id = update.effective_chat.id
            user_id = update.message.from_user.id
            
            # Log chat and user IDs for debugging
            logging.info(f"Waiting for welcome message from chat: {chat_id}, user: {user_id}")

            # Check if the user is an admin or group creator
            user_status = context.bot.get_chat_member(chat_id, user_id).status
            if user_status in ['creator', 'administrator']:
                # Set the custom welcome message
                custom_welcome_messages[chat_id] = update.message.text
                save_welcome_messages(custom_welcome_messages)  # Save to file
                
                # Acknowledge that the welcome message was set
                context.bot.send_message(chat_id=chat_id, text="Custom welcome message set successfully.")
                logging.info(f"Custom welcome message set for chat {chat_id}.")
                
                # Reset the waiting flag
                context.chat_data['waiting_for_welcome_message'] = False
                logging.info("Reset waiting_for_welcome_message flag.")
            else:
                context.bot.send_message(chat_id=chat_id, text="You need to be an admin to set the custom welcome message.")
                logging.info(f"User {user_id} tried to set a welcome message without admin privileges.")
        else:
            logging.info("No action: Bot not waiting for a welcome message.")
    else:
        logging.warning("No message found in the update object.")

def set_welcome_message_callback(update, context):
    chat_id = update.callback_query.message.chat_id
    user_id = update.callback_query.from_user.id

    # Check if the user is an admin or creator
    user_status = context.bot.get_chat_member(chat_id, user_id).status
    if user_status in ['creator', 'administrator']:
        # Set the flag indicating that we're waiting for a custom welcome message
        context.chat_data['waiting_for_welcome_message'] = True
        logging.info(f"Waiting for a welcome message in chat: {chat_id}")
        context.bot.send_message(chat_id=chat_id, text="Please enter the custom welcome message.")
    else:
        # If the user is not an admin or creator, send a response indicating insufficient permissions
        update.callback_query.answer(text="You need to be an admin to use this command.")
        logging.info(f"User {user_id} tried to access set_welcome_message but is not an admin.")

# Function to handle /start command
def start(update, context):
    # Get the user's username
    user_username = update.message.from_user.username
    # Get the chat's title (name)
    chat_name = update.effective_chat.title
    # Send a welcome message to the group with Markdown formatting
    update.message.reply_text(f"Welcome to {chat_name}, @{user_username}, glad to have you onboard. Kindly go thru the pinned messages and let us know if you have any questions!",
                              reply_markup=get_menu_markup())

# Function to handle /menu command
def menu(update, context):
    # Get the user's ID
    user_id = update.message.from_user.id

    # Check if the user is the owner
    is_owner = update.effective_chat.get_member(user_id).status in ['creator', 'administrator']

    # Get the user's username
    user_username = update.message.from_user.username
    # Get the chat's title (name)
    chat_name = update.effective_chat.title
    # Send a welcome message to the group with Markdown formatting
    update.message.reply_text(f"How may I be of service, @{user_username}?",
                              reply_markup=get_menu_markup(is_owner))

# Function to generate menu markup
def get_menu_markup(is_owner=False):
    # Define the menu options
    create_menu_options = [
        [InlineKeyboardButton("Set Welcome Message", callback_data='set_welcome_message'),
         InlineKeyboardButton("View Welcome Message", callback_data='view_welcome_message')],
        [InlineKeyboardButton("Enable Welcome Messages", callback_data='enable_welcome_messages'),
         InlineKeyboardButton("Disable Welcome Messages", callback_data='disable_welcome_messages')],
        [InlineKeyboardButton("Enable GM Notification", callback_data='gmon'),
         InlineKeyboardButton("Disable GM Notification", callback_data='gmoff')],
        [InlineKeyboardButton("Configure Buy Bot", callback_data='configure_buy_bot')],  # New option
    ]
    
    # Create the InlineKeyboardMarkup object
    reply_markup = InlineKeyboardMarkup(create_menu_options)
    return reply_markup

def button(update, context):
    query = update.callback_query
    chat_id = query.message.chat_id
    user_id = query.from_user.id

    # Ensure callback data exists and is a string
    if query.data is None or not isinstance(query.data, str):
        query.answer(text="Invalid callback data.")
        return

    # Handle set and check threshodl options
    if query.data.startswith("set_threshodl"):
        set_threshodl_callback(update, context)
    elif query.data.startswith("check_threshodl"):
        check_threshodl(update, context)
    
    elif query.data == 'set_welcome_message':
        set_welcome_message_callback(update, context)
    elif query.data.startswith("check_status"):
        check_status(update, context)
    elif query.data == 'gmon':
        gmon_callback(update, context)
    elif query.data == 'gmoff':
        gmoff_callback(update, context)
    elif query.data == 'view_welcome_message':
        view_welcome_message(update, context)
    elif query.data == 'disable_welcome_messages':
        disable_welcome_messages(update, context)
    elif query.data == 'configure_buy_bot':
        # Check if the user is the owner
        if context.bot.get_chat_member(chat_id, user_id).status in ['creator', 'administrator']:
            # Store the current menu state before configuring buy bot
            menu_history.append("main_menu")  # Push the current menu state
            configure_buy_bot(update, context)
        else:
            query.answer(text="You need to be an admin to configure the buy bot.")
    elif query.data == 'configure_threshodl_menu':  # Handle the new threshodl menu option
        # Store the current menu state before configuring threshodl
        menu_history.append("buy_bot_menu")  # Push the current buy bot menu state
        configure_threshodl_menu(update, context)
    elif query.data.startswith("activate") or query.data.startswith("deactivate"):
        # Check if the user is the owner
        if context.bot.get_chat_member(chat_id, user_id).status in ['creator', 'administrator']:
            # Extract the currency from the callback data
            currency = query.data.split("_")[1].upper()
            # Call the configure_currency_buy_bot function with the currency
            configure_currency_buy_bot(update, context, currency)
        else:
            query.answer(text="You need to be an admin to configure the buy bot.")
    elif query.data == 'enable_welcome_messages':
        enable_welcome_messages(update, context)
    elif query.data == "back_to_previous_menu":
        # Handle back to previous menu option
        if menu_history:
            previous_menu = menu_history.pop()  # Retrieve the last menu state
            if previous_menu == "main_menu":
                # Recreate the main menu InlineKeyboardMarkup
                reply_markup = get_menu_markup(update)
                # Send the main menu to the user
                query.message.edit_text("Welcome to the main menu:", reply_markup=reply_markup)
            elif previous_menu == "buy_bot_menu":
                # Recreate the buy bot menu
                configure_buy_bot(update, context)
    elif query.data == 'back_to_buy_bot':  # Handle back to the buy bot menu
        configure_buy_bot(update, context)
    else:
        pass

# Function to handle enabling GM notification
def gmon_callback(update, context):
    chat_id = update.callback_query.message.chat_id
    # Check if GM notification is already enabled
    if chat_id in gm_notification_enabled:
        update.callback_query.answer(text="GM notification is already enabled.")
    else:
        # Enable GM notification
        gm_notification_enabled[chat_id] = True
        save_gm_notification_status(gm_notification_enabled)  # Save to file
        update.callback_query.answer(text="GM notification enabled successfully.")

# Function to handle disabling GM notification
def gmoff_callback(update, context):
    chat_id = update.callback_query.message.chat_id
    # Check if GM notification is already disabled
    if chat_id not in gm_notification_enabled:
        update.callback_query.answer(text="GM notification is already disabled.")
    else:
        # Disable GM notification
        del gm_notification_enabled[chat_id]
        save_gm_notification_status(gm_notification_enabled)  # Save to file
        update.callback_query.answer(text="GM notification disabled successfully.")

# Function to send the current UTC time every minute
def send_utc_time(context):
    current_utc_time = datetime.utcnow().strftime("%H:%M:%S")
    message = f"GM, it is now {current_utc_time} UTC time."
    for chat_id in gm_notification_enabled.keys():
        context.bot.send_message(chat_id=chat_id, text=message)

# Function to handle /help command
def help_command(update, context):
    # Available commands with descriptions
    commands = [
        "/start - Start the bot.",
        "/menu - Display the Main Menu.",
        "/help - Show available commands and their descriptions.",
        "/activate_currency - Please send this command in the specific topic you want your currency to be displayed at. Replace the word currency with the actual currency you want to activate. For example, use activate_dinheiros.\nNote: The same currency may be activated in more than one topic if you please. Please ensure you activate the Buy Bot using the Main Menu even after you use this command. This command only exists to mark a topic for a specific currency to be sent to; the Buy Bot still needs to be activated afterward using the Main Menu command.",
        "/deactivate_currency - Please send this command in the specific topic you want your currency to be removed from, replace the word currency with the actual currency you want to deactivate, ex: deactivate_dinheiros",
    ]
    # Send the list of commands with descriptions as a reply
    update.message.reply_text("\n".join(commands))

# Function to handle view welcome message option
def view_welcome_message(update, context):
    chat_id = update.callback_query.message.chat_id
    if context.bot.get_chat_member(chat_id, update.callback_query.from_user.id).status in ['creator', 'administrator']:
        if chat_id in custom_welcome_messages:
            context.bot.send_message(chat_id=chat_id, text=f"The current welcome message is:\n{custom_welcome_messages[chat_id]}")
        else:
            context.bot.send_message(chat_id=chat_id, text="No custom welcome message set.")
    else:
        update.callback_query.answer(text="You need to be an admin to use this command.")

# Function to handle enabling welcome messages
def enable_welcome_messages(update, context):
    chat_id = update.callback_query.message.chat_id
    if context.bot.get_chat_member(chat_id, update.callback_query.from_user.id).status in ['creator', 'administrator']:
        # Check if welcome messages are already enabled
        if chat_id in custom_welcome_messages:
            update.callback_query.answer(text="Welcome messages are already enabled.")
        else:
            # Enable welcome messages
            custom_welcome_messages[chat_id] = "Welcome to the group!"
            save_welcome_messages(custom_welcome_messages)  # Save to file
            update.callback_query.answer(text="Welcome messages enabled successfully.")
    else:
        update.callback_query.answer(text="You need to be an admin to use this command.")

# Function to handle disabling welcome messages
def disable_welcome_messages(update, context):
    chat_id = update.callback_query.message.chat_id
    if context.bot.get_chat_member(chat_id, update.callback_query.from_user.id).status in ['creator', 'administrator']:
        if chat_id in custom_welcome_messages:
            del custom_welcome_messages[chat_id]  # Remove welcome message for the chat
            save_welcome_messages(custom_welcome_messages)  # Save to file
            update.callback_query.answer(text="Welcome messages disabled successfully.")
        else:
            update.callback_query.answer(text="Welcome messages are already disabled.")
    else:
        update.callback_query.answer(text="You need to be an admin to use this command.")

# Function to handle /GM command
def gm_command(update, context):
    global last_activity_time  # Access the global variable
    # Check if the event occurred after the last activity time
    if update.message.date.timestamp() > last_activity_time:
         current_utc_time = datetime.utcnow().strftime("%H:%M:%S")
         update.message.reply_text(f"GM, it is now {current_utc_time} UTC time.")

# Update the last activity time whenever an event is processed
def update_last_activity():
    global last_activity_time
    last_activity_time = time.time()
update_last_activity()

def delete_service_messages(update, context):
    try:
        if update.message.left_chat_member:
            context.bot.delete_message(chat_id=update.effective_chat.id, message_id=update.message.message_id)
    except telegram.error.BadRequest as e:
        # Log the error or handle it as needed
        logging.error(f"Error deleting message: {e}")

def chat_id(update: Update, context: CallbackContext):
    """Send a message with the chat ID."""
    chat_id = update.effective_chat.id
    update.message.reply_text(f"Chat ID: {chat_id}")

def raise_error(update: Update, context: CallbackContext):
    """Raise an error to test the error handler."""
    raise Exception("Calling for dev.")

def message_id(update: Update, context: CallbackContext):
    """Reply with the ID of the message that this command is replying to."""
    reply_to_message = update.message.reply_to_message
    if reply_to_message is not None:
        update.message.reply_text(f"Message ID: {reply_to_message.message_id}")
    else:
        update.message.reply_text("You must reply to a message to use this command.")

def activate_currency_topic(update: Update, context: CallbackContext):
    # Get the user's status in the chat
    user_status = context.bot.get_chat_member(update.effective_chat.id, update.effective_user.id).status

    # If the user is not the owner, exit the function
    if user_status not in ['creator', 'administrator']:
        update.message.reply_text("Only the group admins can use this command.")
        return

    # The first argument is the command itself, e.g. 'activate_dinheiros'
    command = update.message.text
    # Split the command by '_' to get the action and the currency
    action, currency = command.split('_')

    # Check if the action is "activate"
    if action != "/activate":
        return  # Exit the function if the action is not "activate"

    currency_upper = currency.upper()
    reply_to_message = update.message.reply_to_message
    if reply_to_message is not None:
        activation_message_id = reply_to_message.message_id if reply_to_message is not None else None
        update.message.reply_text(f"{currency_upper} buy alerts will be displayed in the current topic.")
    else:
        update.message.reply_text(f"{currency_upper} buy alerts will be displayed in the current topic.")
        activation_message_id = None

    group_name = re.sub(r'\W+', '', update.effective_chat.title)

    # Check if the file exists
    file_path = f'{group_name}_scheduled_jobs.pkl'
    scheduled_jobs = {}
    if os.path.exists(file_path):
        # If the file exists, load the scheduled_jobs dictionary from the file
        with open(file_path, 'rb') as f:
            scheduled_jobs = pickle.load(f)

    # Update the dictionary with the new activation_message_id
    if currency_upper not in scheduled_jobs:
        scheduled_jobs[currency_upper] = []
    scheduled_jobs[currency_upper].append(activation_message_id)

    # Save the updated dictionary back to the file
    with open(file_path, 'wb') as f:
        pickle.dump(scheduled_jobs, f)

# Function to deactivate the buy bot for a specific currency
def deactivate_currency_topic(update: Update, context: CallbackContext):
    # Get the user's status in the chat
    user_status = context.bot.get_chat_member(update.effective_chat.id, update.effective_user.id).status

    # If the user is not the owner or admin, exit the function
    if user_status not in ['creator', 'administrator']:
        update.message.reply_text("Only the group admins can use this command.")
        return

    # The first argument is the command itself, e.g. '/deactivate_dinheiros'
    command = update.message.text
    # Split the command by '_' to get the action and the currency
    action, currency = command.split('_')

    # Check if the action is "deactivate"
    if action != "/deactivate":
        return  # Exit the function if the action is not "deactivate"

    currency_upper = currency.upper()
    group_name = re.sub(r'\W+', '', update.effective_chat.title)

    # Check if the file exists
    file_path = f'{group_name}_scheduled_jobs.pkl'
    if not os.path.exists(file_path):
        update.message.reply_text(f"No active buy alerts found for {currency_upper}.")
        return

    # Load the scheduled_jobs dictionary from the file
    with open(file_path, 'rb') as f:
        scheduled_jobs = pickle.load(f)

    # Check if the currency is in the dictionary
    if currency_upper in scheduled_jobs:
        # Remove the currency's entry from the dictionary
        del scheduled_jobs[currency_upper]

        # Save the updated dictionary back to the file
        with open(file_path, 'wb') as f:
            pickle.dump(scheduled_jobs, f)

        update.message.reply_text(f"{currency_upper} buy alerts deactivated in this topic.")
    else:
        update.message.reply_text(f"No active buy alerts found for {currency_upper}.")

# Dictionary to store min threshodl for each currency
currency_threshodls = {}

def handle_threshodl_input(update, context):
    group_name = update.effective_chat.title
    sanitized_group_name = re.sub(r'\W+', '_', group_name)
    
    # Check if 'waiting_for_threshodl' is present
    if 'waiting_for_threshodl' in context.chat_data:
        currency = context.chat_data['waiting_for_threshodl']
        logging.info(f"Received input for threshold setting for currency: {currency}")
        try:
            # Attempt to convert the input to a float
            threshodl_value = float(update.message.text.strip())
            currency_threshodls[currency] = threshodl_value  # Store the valid threshold
            save_threshodls(sanitized_group_name)  # Save the threshold to the file
            context.bot.send_message(chat_id=update.effective_chat.id, text=f"Threshold for {currency} set to ${threshodl_value:.2f}.")
            logging.info(f"Threshold for {currency} set to ${threshodl_value:.2f}.")
            del context.chat_data['waiting_for_threshodl']  # Reset the waiting flag
        except ValueError:
            # If conversion fails, ask for input again
            context.bot.send_message(chat_id=update.effective_chat.id, text="Invalid input. Please enter a valid numeric value for the threshold.")
            logging.warning("Invalid input received for threshold setting.")
    else:
        logging.warning("handle_threshodl_input called but 'waiting_for_threshodl' flag is not set.")


def load_threshodls(group_name):
    threshodl_file = get_threshodl_file_name(group_name)
    try:
        with open(threshodl_file, "rb") as file:
            loaded_threshodls = pickle.load(file)  # Load from the file
    except FileNotFoundError:
        loaded_threshodls = {}  # Return an empty dictionary if no file exists
    except EOFError:
        loaded_threshodls = {}  # Return an empty dictionary if the file is empty

    # Ensure that all currencies have a threshodl initialized to 0
    for currency in CURRENCIES:
        currency_name = currency.lstrip('$').upper()
        if currency_name not in loaded_threshodls:
            loaded_threshodls[currency_name] = 0

    return loaded_threshodls


def save_threshodls(group_name):
    threshodl_file = get_threshodl_file_name(group_name)
    with open(threshodl_file, "wb") as file:
        pickle.dump(currency_threshodls, file)  # Save the current state of currency_threshodls
    logging.info(f"threshodls saved for group {group_name}.")

def configure_threshodl_menu(update, context):
    group_name = update.effective_chat.title
    global currency_threshodls
    currency_threshodls = load_threshodls(group_name)  # Load the threshodls for this specific group

    # Create threshodl options for all currencies
    threshodl_options = [
        [InlineKeyboardButton(f"Set threshodl for {currency}", callback_data=f"set_threshodl_{currency}")]
        for currency in CURRENCIES
    ]
    
    # Add buttons to check the current threshodl value for each currency
    check_threshodl_options = [
        [InlineKeyboardButton(f"Check threshodl for {currency}", callback_data=f"check_threshodl_{currency}")]
        for currency in CURRENCIES
    ]
    
    # Add "Back" button
    threshodl_options.append([InlineKeyboardButton("Back", callback_data="back_to_buy_bot")])
    
    # Combine the set and check threshodl buttons
    combined_options = threshodl_options + check_threshodl_options
    
    # Create the InlineKeyboardMarkup
    reply_markup = InlineKeyboardMarkup(combined_options)
    
    # Send the threshodl menu to the user
    update.callback_query.message.reply_text("Set or check the current threshodl for currencies:", reply_markup=reply_markup)
    
def check_threshodl(update, context):
    query = update.callback_query
    group_name = update.effective_chat.title
    sanitized_group_name = re.sub(r'\W+', '_', group_name)

    # Load the group-specific threshodls before checking
    global currency_threshodls
    currency_threshodls = load_threshodls(sanitized_group_name)

    # Split the callback data and ensure it is correctly formatted
    callback_data = query.data.split("_")
    
    if len(callback_data) >= 3:  # Ensure the callback data contains enough parts
        currency = callback_data[2].upper()  # Extract the currency part from the callback data
    else:
        query.answer(text="Invalid currency data.")
        return

    # Check if the threshodl is set for this currency
    if currency in currency_threshodls:
        current_threshodl = currency_threshodls[currency]
        message = f"The current threshodl for {currency} is ${current_threshodl:.2f}."
    else:
        message = f"No threshodl set for {currency}."

    # Send the message to the user
    query.message.reply_text(message)

def set_threshodl_callback(update, context):
    query = update.callback_query
    chat_id = query.message.chat_id

    # Extract the currency from the callback data
    try:
        currency = query.data.split("_")[2].upper()  # Extract the currency
    except IndexError:
        currency = None

    # Check if the user is an admin
    if context.bot.get_chat_member(chat_id, query.from_user.id).status in ['creator', 'administrator']:
        if currency:
            context.chat_data['waiting_for_threshodl'] = currency  # Store the currency for which the threshold is being set
            logging.info(f"Waiting for threshold input for currency: {currency}")
            context.bot.send_message(chat_id=chat_id, text=f"Please enter the minimum $ threshold for {currency}.")
        else:
            context.bot.send_message(chat_id=chat_id, text="Error: Currency not found in the callback data.")
    else:
        query.answer(text="You need to be an admin to set the threshold.")
        
def get_threshodl_file_name(group_name):
    sanitized_group_name = re.sub(r'\W+', '_', group_name)  # Sanitize the group name
    return f"currency_threshodls_{sanitized_group_name}.pkl"

def signal_handler(sig, frame):
    scheduler.shutdown(wait=True)  # Wait for running jobs to finish
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)

def job_function():
    update = None  # Pass your actual update object here
    context = None  # Pass your actual context object here
    for currency in CURRENCIES:
        check_file_for_updates(update, context, currency)

# Function to check if a currency's job is running and start it if not
def monitor_activation_status(context: CallbackContext):
    currency_activation_status = load_currency_activation_status()

    for currency, details in currency_activation_status.items():
        if details["active"]:
            for group_info in details["groups"]:
                chat_id = group_info["chat_id"]
                group_name = group_info["group_name"]

                if currency not in scheduled_job:
                    activate_currency_buy_bot_on_startup(context.job_queue, currency, chat_id, group_name, group_info["activation_message_ids"])

# Function to activate the buy bot on bot startup
def activate_currency_buy_bot_on_startup(job_queue, currency, chat_id, group_name, activation_message_ids):
    global scheduled_job

    def job_function(context):
        update = SimpleNamespace(
            effective_chat=SimpleNamespace(id=chat_id, title=group_name)
        )
        check_file_for_updates(update, context, currency)

    job = job_queue.run_repeating(job_function, interval=10, first=0)
    scheduled_job[currency] = job

def send_chat_id(update: Update, context: CallbackContext):
    """Send a message with the chat ID."""
    chat_id = update.effective_chat.id
    update.message.reply_text(f"Chat ID: {chat_id}")
    
def monitor_and_reactivate_jobs(context):
    try:
        bot_token = TOKEN
        # Load the activation status from file
        currency_activation_status = load_currency_activation_status()

        # Re-activate currencies based on saved activation status
        if bot_token in currency_activation_status:
            for currency, details in currency_activation_status[bot_token].items():
                for group_info in details["groups"]:
                    chat_id = group_info["chat_id"]
                    group_name = group_info["group_name"]

                    # Check if the job for this currency is active
                    if currency not in scheduled_job or scheduled_job[currency] is None or not scheduled_job[currency].next_run_time:
                        logging.info(f"Reactivating {currency} for group {group_name} (Chat ID: {chat_id})")
                        activate_currency_buy_bot_on_startup(context.job_queue, currency, chat_id, group_name, group_info["activation_message_ids"])
                    else:
                        logging.info(f"{currency} for group {group_name} (Chat ID: {chat_id}) is already active")
    except Exception as e:
        logging.error(f"Exception occurred in monitor_and_reactivate_jobs: {e}")
        print(f"Exception occurred in monitor_and_reactivate_jobs: {e}")

def main():
    try:
        # Create the Request with increased timeout
        request = Request(con_pool_size=8, connect_timeout=120, read_timeout=120)

        # Create the Bot with the custom Request object
        bot = Bot(TOKEN, request=request)

        # Create the Updater with the custom Bot
        updater = Updater(bot=bot, use_context=True)

        # Get the dispatcher to register handlers
        dp = updater.dispatcher
        
        # Load custom welcome messages
        global custom_welcome_messages
        custom_welcome_messages = load_welcome_messages()  

        # Add command handlers
        dp.add_handler(CommandHandler("start", start))
        dp.add_handler(CommandHandler("menu", menu))
        dp.add_handler(CommandHandler("help", help_command))
        dp.add_handler(CommandHandler("GM", gm_command))
        dp.add_handler(CommandHandler("send_chat_id", send_chat_id))
        dp.add_handler(CommandHandler("call_dev", raise_error))
        dp.add_handler(CommandHandler("message_id", message_id))

        # Add callback query handler for inline keyboard buttons
        dp.add_handler(CallbackQueryHandler(button))
        
        # Add message handler for threshodl input - Ensure this is at the highest priority
        dp.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_threshodl_input), group=0)

        # Handle regular messages - moved to a lower priority group
        dp.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_messages), group=1)

        # Handle new members joining the group
        dp.add_handler(MessageHandler(Filters.status_update.new_chat_members, new_chat_members))

        # Handle left chat member messages
        dp.add_handler(MessageHandler(Filters.status_update.left_chat_member, delete_service_messages))

        # Register the error handler
        dp.add_error_handler(error_handler)

        # Add command handlers for activating and deactivating currency topics
        dp.add_handler(MessageHandler(Filters.command & Filters.regex('^/activate_.*'), activate_currency_topic))
        dp.add_handler(MessageHandler(Filters.command & Filters.regex('^/deactivate_.*'), deactivate_currency_topic))

        # Initialize the APScheduler
        jobstores = {'default': MemoryJobStore()}
        executors = {'default': ThreadPoolExecutor(1)}  # Only allow one job at a time
        job_defaults = {'coalesce': False, 'max_instances': 1}

        global scheduler
        scheduler = BackgroundScheduler(jobstores=jobstores, executors=executors, job_defaults=job_defaults, timezone=utc)
        
        # Schedule the job to run every 10 seconds
        scheduler.add_job(job_function, 'interval', seconds=10, max_instances=1)

        # Schedule the job to send UTC time every minute
        scheduler.add_job(send_utc_time, 'cron', hour='*', args=[updater], timezone=utc)

        # Schedule the job to monitor and reactivate jobs every minute
        scheduler.add_job(monitor_and_reactivate_jobs, 'interval', minutes=1, args=[updater], timezone=utc)

        # Start the APScheduler
        scheduler.start()

        # Ensure the necessary pickle files exist or create them
        required_pkl_files = [WELCOME_MESSAGES_FILE, GM_NOTIFICATION_FILE, CURRENCY_ACTIVATION_FILE]
        for pkl_file in required_pkl_files:
            if not os.path.exists(pkl_file):
                with open(pkl_file, 'wb') as f:
                    pickle.dump({}, f)

        # Load currency activation status and re-activate all currencies
        currency_activation_status = load_currency_activation_status()

        # Debugging: Log the loaded activation status
        logging.info(f"Loaded currency_activation_status: {currency_activation_status}")

        # Reactivate currencies based on saved activation status
        if TOKEN in currency_activation_status:
            for currency, details in currency_activation_status[TOKEN].items():
                logging.info(f"Reactivating jobs for currency: {currency}, details: {details}")
                for group_info in details.get("groups", []):
                    chat_id = group_info["chat_id"]
                    group_name = group_info["group_name"]
                    activate_currency_buy_bot_on_startup(updater.job_queue, currency, chat_id, group_name, group_info["activation_message_ids"])

        # Start the Bot
        updater.start_polling()
        logging.info("Bot is running...")

        # Run the bot until you press Ctrl-C
        updater.idle()

    except Exception as e:
        logging.error(f"Exception occurred in main: {e}")
        print(f"Exception occurred in main: {e}")

if __name__ == '__main__':
    main()
