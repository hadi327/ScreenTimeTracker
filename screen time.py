import pygetwindow as gw
import time
import sqlite3
from pynput import mouse, keyboard
from collections import defaultdict

# --- CONFIGURATION ---
IDLE_THRESHOLD = 120  # 2 minutes of no input = "Idle"
DB_NAME = "screentime.db"


class ScreenTracker:
    def __init__(self):
        self.last_activity = time.time()
        self.data = defaultdict(float)
        self.init_db()
        self.start_listeners()

    def init_db(self):
        """Creates the database table if it doesn't exist."""
        conn = sqlite3.connect(DB_NAME)
        conn.execute('''CREATE TABLE IF NOT EXISTS usage 
                        (app_name TEXT, duration REAL, date TEXT)''')
        conn.close()

    def start_listeners(self):
        """Sets up background listeners for mouse and keyboard."""

        def update_activity(*args):
            self.last_activity = time.time()

        self.m_listener = mouse.Listener(on_move=update_activity, on_click=update_activity)
        self.k_listener = keyboard.Listener(on_press=update_activity)
        self.m_listener.start()
        self.k_listener.start()

    def get_category(self, title):
        """Groups window titles into readable categories."""
        title = title.lower()
        if any(w in title for w in ['visual studio', 'code', 'terminal', 'pycharm']):
            return "💻 Development"
        if any(w in title for w in ['youtube', 'netflix', 'spotify', 'vlc']):
            return "🎬 Entertainment"
        if any(w in title for w in ['chrome', 'firefox', 'edge']):
            return "🌐 Browsing"
        if any(w in title for w in ['discord', 'slack', 'whatsapp', 'teams']):
            return "💬 Communication"
        return "⚙️ Other"

    def save_to_db(self):
        """Persists the current session data to SQLite."""
        conn = sqlite3.connect(DB_NAME)
        today = time.strftime("%Y-%m-%d")
        for app, duration in self.data.items():
            conn.execute("INSERT INTO usage (app_name, duration, date) VALUES (?, ?, ?)",
                         (app, duration, today))
        conn.commit()
        conn.close()
        # Reset local cache after saving
        self.data.clear()

    def run(self):
        print("🕒 Tracker active. Monitoring window focus and activity...")
        print("Press Ctrl+C to save and exit.")
        try:
            while True:
                current_time = time.time()
                # Only record if the user is NOT idle
                if current_time - self.last_activity < IDLE_THRESHOLD:
                    active_window = gw.getActiveWindow()
                    if active_window and active_window.title:
                        category = self.get_category(active_window.title)
                        self.data[category] += 1

                # Save to DB every 60 seconds to prevent data loss
                if int(current_time) % 60 == 0:
                    self.save_to_db()

                time.sleep(1)
        except KeyboardInterrupt:
            self.save_to_db()
            self.show_final_stats()

    def show_final_stats(self):
        """Reads from DB to show total stats for the day."""
        conn = sqlite3.connect(DB_NAME)
        today = time.strftime("%Y-%m-%d")
        cursor = conn.execute("SELECT app_name, SUM(duration) FROM usage WHERE date=? GROUP BY app_name", (today,))

        print("\n\n" + "📊 TODAY'S PRODUCTIVITY REPORT")
        print("-" * 40)
        total_sec = 0
        results = cursor.fetchall()
        for app, duration in sorted(results, key=lambda x: x[1], reverse=True):
            total_sec += duration
            print(f"{app:<20} | {duration / 60:>6.2f} minutes")

        print("-" * 40)
        print(f"Total Active Time: {total_sec / 3600:.2f} hours")
        conn.close()


if __name__ == "__main__":
    tracker = ScreenTracker()
    tracker.run()