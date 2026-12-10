import telebot
import time
import json
import os
import sys
import random
import urllib.request
import threading

from dashboard import make_dashboard

TOKEN = os.getenv("BOT_TOKEN")
CHANNEL = "@dailyearning0208"
API = "https://draw.ar-lottery01.com/WinGo/WinGo_1M/GetHistoryIssuePage.json"

if not TOKEN:
    raise SystemExit("BOT_TOKEN missing!")

bot = telebot.TeleBot(TOKEN)

LEVELS = [10, 30, 80, 150, 810, 1500, 4500, 15000]
DATA_FILE = os.path.expanduser("~/results.json")
HISTORY_FILE = os.path.expanduser("~/pl_history.json")

data = {
    "wins": 0,
    "losses": 0,
    "pending": {},
    "last_posted": "",
    "current_bet": 10,
    "current_level": 1,
    "total_pl": 0,
    "rows": [],
    "stop_after_win": False,
    "stopped_after_win": False
}


def load_data():
    global data

    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE) as f:
                data.update(json.load(f))
        except Exception as e:
            print("Load error:", e)

    defaults = {
        "rows": [],
        "pending": {},
        "wins": 0,
        "losses": 0,
        "current_bet": 10,
        "current_level": 1,
        "total_pl": 0,
        "last_posted": "",
        "stop_after_win": False,
        "stopped_after_win": False
    }

    for key, value in defaults.items():
        data.setdefault(key, value)


def save_data():
    temp_file = DATA_FILE + ".tmp"

    with open(temp_file, "w") as f:
        json.dump(data, f, indent=2)

    os.replace(temp_file, DATA_FILE)


def start_new_session():
    previous = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "wins": data["wins"],
        "losses": data["losses"],
        "total_pl": data["total_pl"],
        "rows": data["rows"][:]
    }

    if previous["wins"] or previous["losses"] or previous["rows"]:
        history = []

        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE) as f:
                    history = json.load(f)
            except Exception:
                pass

        history.append(previous)

        with open(HISTORY_FILE, "w") as f:
            json.dump(history, f, indent=2)

    # NEW SESSION RESET
    data["wins"] = 0
    data["losses"] = 0
    data["total_pl"] = 0
    data["current_bet"] = 10
    data["current_level"] = 1

    data["pending"] = {}
    data["rows"] = []
    data["last_posted"] = ""

    data["stopped_after_win"] = False
    data["stop_after_win"] = False

    save_data()

    print("FRESH SESSION STARTED")
    print("OLD HISTORY PRESERVED")
    print("CHART RESET SUCCESSFULLY")
    print("STARTING BET: 10")


def get_results():
    req = urllib.request.Request(
        API,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(req, timeout=15) as response:
        result = json.loads(response.read())

    if result.get("code") != 0:
        raise ValueError("API error")

    return result["data"]["list"]


def win_rate():
    total = data["wins"] + data["losses"]

    if total == 0:
        return 0

    return data["wins"] / total * 100


def post_dashboard(period):
    try:
        path = make_dashboard(
            str(period),
            data["rows"],
            data["total_pl"],
            win_rate(),
            data.get("current_level", 1),
            data.get("current_bet", 10),
            "SIMULATION ONLY" if data.get("current_level", 1) > 8 else "ACTIVE"
        )

        with open(path, "rb") as photo:
            bot.send_photo(
                CHANNEL,
                photo,
                caption=""
            )

        print("Dashboard posted:", period)

    except Exception as e:
        print("Dashboard error:", e)


def settle_results(results):
    for item in results:
        period = str(item["issueNumber"])

        if period not in data["pending"]:
            continue

        entry = data["pending"][period]
        prediction = entry["prediction"]
        bet = int(entry["bet"])

        number = int(item["number"])
        actual = "BIG" if number >= 5 else "SMALL"

        if prediction == actual:
            status = "WIN"
            message = "🟢 Ｗ Ｉ Ｎ 🏆"

            sticker_path = os.path.expanduser("~/win.webp")

            data["wins"] += 1
            data["total_pl"] += bet
            data["current_bet"] = 10
            data["current_level"] = 1

            if data.get("stop_after_win", False):
                data["stop_after_win"] = False
                data["stopped_after_win"] = True

        else:
            status = "LOSS"
            message = "🔴 Ｌ Ｏ Ｓ Ｓ 📉"

            sticker_path = os.path.expanduser("~/loss.webp")

            data["losses"] += 1
            data["total_pl"] -= bet
            if data.get("current_level", 1) < len(LEVELS):
                data["current_level"] += 1
                data["current_bet"] = LEVELS[data["current_level"] - 1]
            else:
                data["current_level"] = 9
                data["current_bet"] = 45000
                print("8 LEVELS COMPLETE - 45000 SIMULATION ONLY")

        for row in data["rows"]:
            if row["period"] == period:
                row["status"] = status
                break

        del data["pending"][period]

        save_data()

        try:
            bot.send_message(CHANNEL, message)

            if os.path.exists(sticker_path):
                with open(sticker_path, "rb") as sticker:
                    bot.send_sticker(CHANNEL, sticker)

            print("Result sent:", period, status)

        except Exception as e:
            print("Result post error:", e)

        print(
            "SETTLED:", period, status,
            "Bet:", bet,
            "Next bet:", data["current_bet"],
            "P/L:", data["total_pl"]
        )

        if status == "WIN" and data.get("stopped_after_win", False):
            post_dashboard(period)

            custom_message = """👑 ✦ DM FIRST VIP PREDICTION ✦ 👑
🔥 4–5 LEVEL PREMIUM SIGNALS 🔥

📅 PREDICTION SCHEDULE

⏰ 10:00 AM - 10:30 AM
⏰ 12:00 PM - 12:30 PM
⏰ 02:00 PM - 02:30 PM
⏰ 04:00 PM - 04:30 PM
⏰ 08:00 PM - 08:30 PM
⏰ 10:00 PM - 10:30 PM

💎 @WINWIZ2
📢 Channel: https://t.me/dailyearning0208

🔗 REGISTER HERE:
https://www.dmfirst0.com/#/register?invitationCode=391791124122
👑 VIP PREDICTION 👑"""

            try:
                bot.send_message(CHANNEL, custom_message)
                print("CUSTOM STOP MESSAGE SENT")
            except Exception as e:
                print("Custom message error:", e)

            print("STOPWIN COMPLETE: Final dashboard updated.")


def make_prediction(results):
    if data.get("stopped_after_win", False) or data.get("current_level", 1) > 17:
        return

    latest = str(results[0]["issueNumber"])
    next_period = str(int(latest) + 1)

    if next_period in data["pending"]:
        return

    if data["last_posted"] == next_period:
        return

    last_predictions = [
        row.get("prediction")
        for row in data["rows"][-4:]
        if row.get("prediction") in ("BIG", "SMALL")
    ]

    if len(last_predictions) >= 3 and len(set(last_predictions[-3:])) == 1:
        prediction = (
            "SMALL" if last_predictions[-1] == "BIG" else "BIG"
        )
    else:
        prediction = random.choice(["BIG", "SMALL"])

    bet = int(data["current_bet"])

    data["pending"][next_period] = {
        "prediction": prediction,
        "bet": bet
    }

    data["rows"].append({
        "period": next_period,
        "prediction": prediction,
        "bet": bet,
        "status": "WAIT"
    })

    # Current session chart: latest 9 rows only
    data["rows"] = data["rows"][-9:]

    data["last_posted"] = next_period

    save_data()

    post_dashboard(next_period)

    print("PREDICTION:", next_period, prediction, bet)



def sync_control_flags():
    try:
        with open(DATA_FILE) as f:
            disk_data = json.load(f)
        for key in ("stop_after_win", "stopped_after_win"):
            if key in disk_data:
                data[key] = disk_data[key]
    except Exception as e:
        print("Control sync error:", e)


def worker():
    while True:
        try:
            sync_control_flags()
            results = get_results()
            settle_results(results)
            make_prediction(results)

        except Exception as e:
            print("Worker error:", e)

        time.sleep(3)


@bot.message_handler(commands=["stopwin"])
def stopwin(message):
    data["stop_after_win"] = True
    data["stopped_after_win"] = False

    save_data()

    bot.reply_to(
        message,
        "⏳ Auto-stop armed! Next confirmed WIN par predictions stop ho jayengi."
    )


@bot.message_handler(commands=["startwin"])
def startwin(message):
    data["stopped_after_win"] = False
    data["stop_after_win"] = False
    save_data()
    bot.reply_to(message, "STARTWIN: Predictions resumed!")


@bot.message_handler(commands=["start"])
def start(message):
    data["stopped_after_win"] = False
    data["stop_after_win"] = False

    save_data()

    bot.reply_to(
        message,
        "✅ WINWIZ Dashboard Bot is running!"
    )


@bot.message_handler(commands=["stats"])
def show_stats(message):
    bot.reply_to(
        message,
        f"WINS: {data['wins']}\n"
        f"LOSSES: {data['losses']}\n"
        f"P/L: ₹{data['total_pl']:+}\n"
        f"NEXT BET: ₹{data['current_bet']:,}\n"
        f"WIN RATE: {win_rate():.1f}%"
    )



def terminal_controls():
    if not sys.stdin.isatty():
        return
    while True:
        try:
            command = input().strip().lower().lstrip("/")

            if command == "stopwin":
                data["stop_after_win"] = True
                data["stopped_after_win"] = False
                save_data()
                print("STOPWIN ACTIVATED")

            elif command == "startwin":
                data["stop_after_win"] = False
                data["stopped_after_win"] = False
                save_data()
                print("STARTWIN ACTIVATED")

        except EOFError:
            break
        except Exception as e:
            print("Control error:", e)



load_data()

if "--fresh" in sys.argv:
    start_new_session()
else:
    print("CONTINUING PREVIOUS SESSION")

print("WINWIZ DASHBOARD BOT STARTED")

threading.Thread(target=worker, daemon=True).start()
threading.Thread(target=terminal_controls, daemon=True).start()

bot.infinity_polling()
