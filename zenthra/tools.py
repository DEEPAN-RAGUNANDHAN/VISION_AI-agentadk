# tools.py - Complete working version with Vision Control + Rate Limiting + Smart Workflows

from memory.storage import MemoryStore
from duckduckgo_search import DDGS
from datetime import datetime
import re
import os
from pathlib import Path
import pickle
import base64
from email.mime.text import MIMEText
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import pyautogui
import time
import subprocess
import pygetwindow as gw
import google.generativeai as genai
import json
import threading

# Initialize persistent memory
memory_store = MemoryStore()

# Safety settings for pyautogui
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.5

# Gmail API setup
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly',
          'https://www.googleapis.com/auth/gmail.send']

# Configure Gemini Vision with rate limiting
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
vision_model = genai.GenerativeModel('gemini-1.5-flash')

# Rate limiter for vision calls
_vision_lock = threading.Lock()
_last_vision_call = 0


def _rate_limit_vision():
    """Enforce rate limiting for vision API calls"""
    global _last_vision_call
    with _vision_lock:
        now = time.time()
        elapsed = now - _last_vision_call
        if elapsed < 5:
            time.sleep(5 - elapsed)
        _last_vision_call = time.time()


# ==================== MEMORY TOOLS ====================

def remember(info: str) -> str:
    """Store important information with automatic categorization"""
    info_lower = info.lower()

    if "name is" in info_lower or "i'm" in info_lower or "i am" in info_lower:
        patterns = [r"name is (\w+)", r"i'm (\w+)", r"i am (\w+)", r"call me (\w+)"]
        for pattern in patterns:
            match = re.search(pattern, info_lower)
            if match:
                name = match.group(1).capitalize()
                memory_store.add_memory(name, category="personal", key="name", importance=10)
                return f"Got it! I'll remember your name is {name}."

    elif "allergic" in info_lower or "allergy" in info_lower:
        memory_store.add_memory(info, category="health", key="allergy", importance=10)
        return f"Important: I'll remember this allergy information."

    elif "work" in info_lower or "job" in info_lower or "company" in info_lower:
        memory_store.add_memory(info, category="personal", key="work", importance=8)
        return f"Noted your work information."

    elif "like" in info_lower or "love" in info_lower or "favorite" in info_lower or "prefer" in info_lower:
        memory_store.add_memory(info, category="preferences", importance=7)
        return f"I'll remember your preference."

    elif "birthday" in info_lower or "born" in info_lower:
        memory_store.add_memory(info, category="personal", key="birthday", importance=9)
        return f"I'll remember this important date!"

    else:
        memory_store.add_memory(info, category="general", importance=5)
        return f"Remembered: {info}"


def recall_memory(query: str = None) -> str:
    """Retrieve stored memories, optionally filtered by query"""
    if query:
        results = memory_store.search_memory(query)
        if not results:
            return f"I don't have any memories about '{query}'."

        memory_lines = []
        for category, key, value in results:
            memory_lines.append(f"- [{category}] {value}")
        return "Found these memories:\n" + "\n".join(memory_lines)

    else:
        all_memories = memory_store.get_all_memories()
        if not all_memories:
            return "I don't have any memories stored yet."

        categories = {}
        for category, key, value in all_memories:
            if category not in categories:
                categories[category] = []
            categories[category].append(value)

        output = "Here's what I remember about you:\n\n"
        for category, memories in categories.items():
            output += f"**{category.upper()}:**\n"
            for memory in memories:
                output += f"  - {memory}\n"
            output += "\n"

        return output.strip()


def get_my_info(info_type: str) -> str:
    """Get specific info about the user"""
    info_type_lower = info_type.lower()

    if "name" in info_type_lower:
        memories = memory_store.get_memories_by_category("personal")
        for key, value in memories:
            if key == "name":
                return f"Your name is {value}."
        return "I don't have your name stored."

    elif "allerg" in info_type_lower:
        memories = memory_store.get_memories_by_category("health")
        allergies = [value for key, value in memories if key == "allergy"]
        if allergies:
            return "Your allergies: " + ", ".join(allergies)
        return "I don't have any allergy information stored."

    elif "work" in info_type_lower or "job" in info_type_lower:
        memories = memory_store.get_memories_by_category("personal")
        for key, value in memories:
            if key == "work":
                return f"Work info: {value}"
        return "I don't have your work information stored."

    else:
        return recall_memory(info_type)


def set_preference(key: str, value: str) -> str:
    """Set a user preference"""
    memory_store.set_preference(key, value)
    return f"Preference updated: {key} = {value}"


def get_preferences() -> str:
    """Get all user preferences"""
    prefs = memory_store.get_all_preferences()
    if not prefs:
        return "No preferences set yet."

    pref_list = "\n".join([f"  - {key}: {value}" for key, value in prefs])
    return f"Your preferences:\n{pref_list}"


# ==================== TASK TOOLS ====================

def add_task(task: str, due_date: str = None) -> str:
    """Add a task with optional due date"""
    task_id = memory_store.add_task(task, due_date)
    if due_date:
        return f"Task added (ID: {task_id}): {task} (due: {due_date})"
    return f"Task added (ID: {task_id}): {task}"


def list_tasks() -> str:
    """Show all pending tasks"""
    tasks = memory_store.get_tasks("pending")
    if not tasks:
        return "No pending tasks. You're all caught up!"

    task_list = []
    for task_id, task, due_date in tasks:
        if due_date:
            task_list.append(f"{task_id}. {task} (due: {due_date})")
        else:
            task_list.append(f"{task_id}. {task}")

    return "Your tasks:\n" + "\n".join(task_list)


def complete_task(task_id: int) -> str:
    """Mark a task as complete"""
    memory_store.complete_task(task_id)
    return f"✓ Task {task_id} completed!"


# ==================== WEB & UTILITY TOOLS ====================

def search_web(query: str) -> str:
    """Search the web for current information"""
    try:
        ddgs = DDGS()
        results = ddgs.text(query, max_results=3)

        if not results:
            return f"No results found for: {query}"

        answer = f"Search results for '{query}':\n\n"
        for i, result in enumerate(results, 1):
            answer += f"{i}. {result['title']}\n{result['body'][:200]}...\n\n"

        return answer
    except Exception as e:
        return f"Search failed: {str(e)}"


def get_weather(location: str = "Hyderabad") -> str:
    """Get current weather for a location"""
    try:
        ddgs = DDGS()
        query = f"weather {location} today"
        results = ddgs.text(query, max_results=1)

        if results:
            return f"Weather in {location}:\n{results[0]['body']}"
        else:
            return f"Couldn't fetch weather for {location}"
    except Exception as e:
        return f"Weather lookup failed: {str(e)}"


def get_current_time() -> str:
    """Get the current date and time"""
    now = datetime.now()
    return f"Current date and time: {now.strftime('%A, %B %d, %Y at %I:%M %p')}"


def calculate(expression: str) -> str:
    """Perform mathematical calculations"""
    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return f"{expression} = {result}"
    except Exception as e:
        return f"Calculation error: {str(e)}"


# ==================== FILE TOOLS ====================

def create_note(filename: str, content: str) -> str:
    """Create or update a text file"""
    try:
        notes_dir = Path("zentra_notes")
        notes_dir.mkdir(exist_ok=True)

        filepath = notes_dir / f"{filename}.txt"
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        return f"✓ Note saved: {filename}.txt"
    except Exception as e:
        return f"Failed to create note: {str(e)}"


def read_note(filename: str) -> str:
    """Read a saved note"""
    try:
        filepath = Path("zentra_notes") / f"{filename}.txt"

        if not filepath.exists():
            return f"Note '{filename}' not found."

        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()

        return f"Note: {filename}\n\n{content}"
    except Exception as e:
        return f"Failed to read note: {str(e)}"


def list_notes() -> str:
    """List all saved notes"""
    try:
        notes_dir = Path("zentra_notes")
        if not notes_dir.exists():
            return "No notes saved yet."

        notes = [f.stem for f in notes_dir.glob("*.txt")]
        if not notes:
            return "No notes saved yet."

        return "Your notes:\n" + "\n".join([f"  - {note}" for note in notes])
    except Exception as e:
        return f"Failed to list notes: {str(e)}"


def append_to_note(filename: str, content: str) -> str:
    """Add content to an existing note"""
    try:
        notes_dir = Path("zentra_notes")
        notes_dir.mkdir(exist_ok=True)

        filepath = notes_dir / f"{filename}.txt"
        with open(filepath, "a", encoding="utf-8") as f:
            f.write("\n" + content)

        return f"✓ Added to note: {filename}.txt"
    except Exception as e:
        return f"Failed to append to note: {str(e)}"


# ==================== EMAIL TOOLS ====================

def _get_gmail_service():
    """Authenticate and return Gmail service"""
    creds = None

    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)

        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)

    return build('gmail', 'v1', credentials=creds)


def check_emails(max_results: int = 5) -> str:
    """Check recent emails from inbox"""
    try:
        service = _get_gmail_service()
        results = service.users().messages().list(
            userId='me',
            labelIds=['INBOX'],
            maxResults=max_results
        ).execute()

        messages = results.get('messages', [])
        if not messages:
            return "No recent emails."

        email_summaries = []
        for msg in messages:
            message = service.users().messages().get(userId='me', id=msg['id']).execute()
            headers = message['payload']['headers']

            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
            sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown')

            email_summaries.append(f"From: {sender}\nSubject: {subject}\n")

        return "Recent emails:\n\n" + "\n".join(email_summaries)
    except Exception as e:
        return f"Failed to check emails: {str(e)}"


def send_email(to: str, subject: str, body: str) -> str:
    """Send an email"""
    try:
        service = _get_gmail_service()

        message = MIMEText(body)
        message['to'] = to
        message['subject'] = subject

        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        send_message = {'raw': raw}

        service.users().messages().send(userId='me', body=send_message).execute()
        return f"✓ Email sent to {to}"
    except Exception as e:
        return f"Failed to send email: {str(e)}"


def count_unread_emails() -> str:
    """Count unread emails"""
    try:
        service = _get_gmail_service()
        results = service.users().messages().list(
            userId='me',
            labelIds=['INBOX', 'UNREAD']
        ).execute()

        count = results.get('resultSizeEstimate', 0)
        return f"You have {count} unread emails."
    except Exception as e:
        return f"Failed to count emails: {str(e)}"


# ==================== COMPUTER CONTROL TOOLS ====================

def click_mouse(x: int = None, y: int = None, button: str = "left") -> str:
    """Click mouse at position"""
    try:
        if x is not None and y is not None:
            pyautogui.click(x, y, button=button)
            return f"✓ Clicked at ({x}, {y})"
        else:
            pyautogui.click(button=button)
            return "✓ Clicked at current position"
    except Exception as e:
        return f"Click failed: {str(e)}"


def type_on_keyboard(text: str) -> str:
    """Type text using keyboard"""
    try:
        pyautogui.write(text, interval=0.05)
        time.sleep(0.3)
        return f"✓ Typed: {text}"
    except Exception as e:
        return f"Typing failed: {str(e)}"


def press_keyboard_key(key: str) -> str:
    """Press a keyboard key"""
    try:
        pyautogui.press(key)
        time.sleep(0.3)
        return f"✓ Pressed key: {key}"
    except Exception as e:
        return f"Key press failed: {str(e)}"


def press_hotkey(keys: str) -> str:
    """Press key combination (format: 'ctrl+c')"""
    try:
        key_list = keys.split('+')
        pyautogui.hotkey(*key_list)
        time.sleep(0.3)
        return f"✓ Pressed hotkey: {keys}"
    except Exception as e:
        return f"Hotkey failed: {str(e)}"


def take_screenshot(filename: str = None) -> str:
    """Take a screenshot"""
    try:
        if filename is None:
            filename = f"screenshot_{int(time.time())}.png"

        screenshot = pyautogui.screenshot()
        screenshot.save(filename)
        return f"✓ Screenshot saved: {filename}"
    except Exception as e:
        return f"Screenshot failed: {str(e)}"


def open_app(app_name: str) -> str:
    """Open an application"""
    try:
        subprocess.Popen(['start', app_name], shell=True)
        time.sleep(2)
        return f"✓ Opened: {app_name}"
    except Exception as e:
        return f"Open app failed: {str(e)}"


def open_url(url: str, browser: str = "chrome") -> str:
    """Open URL in web browser"""
    try:
        if browser.lower() == "brave":
            subprocess.Popen(['start', 'brave', url], shell=True)
        elif browser.lower() == "chrome":
            subprocess.Popen(['start', 'chrome', url], shell=True)
        elif browser.lower() == "firefox":
            subprocess.Popen(['start', 'firefox', url], shell=True)
        else:
            subprocess.Popen(['start', url], shell=True)

        time.sleep(3)
        return f"✓ Opened URL: {url} in {browser}"
    except Exception as e:
        return f"Open URL failed: {str(e)}"


def scroll_screen(amount: int) -> str:
    """Scroll the screen"""
    try:
        pyautogui.scroll(amount)
        return f"✓ Scrolled: {amount}"
    except Exception as e:
        return f"Scroll failed: {str(e)}"


def get_mouse_position() -> str:
    """Get current mouse position"""
    try:
        x, y = pyautogui.position()
        return f"Mouse position: ({x}, {y})"
    except Exception as e:
        return f"Failed to get position: {str(e)}"


# ==================== SMART WORKFLOWS (NO VISION NEEDED) ====================

def youtube_workflow(song_name: str, browser: str = "chrome") -> str:
    """Search YouTube and play a song - NO VISION API NEEDED"""
    try:
        results = []

        # Step 1: Open YouTube
        youtube_url = "https://www.youtube.com"
        if browser.lower() == "brave":
            subprocess.Popen(['start', 'brave', youtube_url], shell=True)
        elif browser.lower() == "chrome":
            subprocess.Popen(['start', 'chrome', youtube_url], shell=True)
        else:
            subprocess.Popen(['start', youtube_url], shell=True)

        results.append(f"✓ Opened YouTube in {browser}")
        time.sleep(5)  # Wait for page load

        # Step 2: Click search box (typical YouTube position)
        pyautogui.click(600, 100)
        time.sleep(1)
        results.append("✓ Clicked search box")

        # Step 3: Type song name
        pyautogui.write(song_name, interval=0.05)
        time.sleep(0.5)
        results.append(f"✓ Typed: {song_name}")

        # Step 4: Press Enter
        pyautogui.press('enter')
        time.sleep(4)  # Wait for search results
        results.append("✓ Searching...")

        # Step 5: Click first video result
        pyautogui.click(400, 350)
        time.sleep(1)
        results.append("✓ Clicked first video")

        return "\n".join(results) + f"\n\n🎵 Now playing: {song_name}"

    except Exception as e:
        return f"YouTube workflow failed: {str(e)}"


def google_search_workflow(query: str, browser: str = "chrome") -> str:
    """Search Google - NO VISION API NEEDED"""
    try:
        # Open Google with search query
        search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"

        if browser.lower() == "brave":
            subprocess.Popen(['start', 'brave', search_url], shell=True)
        elif browser.lower() == "chrome":
            subprocess.Popen(['start', 'chrome', search_url], shell=True)
        else:
            subprocess.Popen(['start', search_url], shell=True)

        time.sleep(3)
        return f"✓ Searched Google for: {query}"

    except Exception as e:
        return f"Google search failed: {str(e)}"


# ==================== VISION-GUIDED AUTOMATION ====================

def analyze_screen_and_act(task: str) -> str:
    """Analyze screen with vision AI and perform the next action to accomplish task"""
    try:
        _rate_limit_vision()

        screenshot = pyautogui.screenshot()
        screen_width, screen_height = pyautogui.size()

        prompt = f"""You are controlling a computer to accomplish this task: {task}

Current screen resolution: {screen_width}x{screen_height}

Analyze this screenshot and decide the NEXT SINGLE ACTION.

Respond ONLY with valid JSON (no markdown, no code blocks):
{{
  "action": "click|type|scroll|press_key|done|wait",
  "x": pixel_coordinate,
  "y": pixel_coordinate,
  "text": "text to type",
  "key": "enter|tab|esc",
  "scroll_amount": 3,
  "reasoning": "why this action",
  "wait_seconds": 2
}}

Rules:
- Give exact pixel coordinates for clicks (0,0 is top-left)
- Only ONE action per response
- If task complete, use "done"
- If need to wait for page load, use "wait"
"""

        response = vision_model.generate_content([prompt, screenshot])
        action_text = response.text.strip()

        if "```json" in action_text:
            action_text = action_text.split("```json")[1].split("```")[0].strip()
        elif "```" in action_text:
            action_text = action_text.split("```")[1].split("```")[0].strip()

        action = json.loads(action_text)
        action_type = action.get("action")

        if action_type == "click":
            x, y = action.get("x"), action.get("y")
            pyautogui.click(x, y)
            time.sleep(1)
            return f"✓ Clicked at ({x}, {y}) - {action.get('reasoning')}"

        elif action_type == "type":
            text = action.get("text")
            pyautogui.write(text, interval=0.05)
            time.sleep(0.5)
            return f"✓ Typed: {text}"

        elif action_type == "press_key":
            key = action.get("key")
            pyautogui.press(key)
            time.sleep(0.5)
            return f"✓ Pressed: {key}"

        elif action_type == "scroll":
            amount = action.get("scroll_amount", 3)
            pyautogui.scroll(amount)
            time.sleep(0.5)
            return f"✓ Scrolled: {amount}"

        elif action_type == "wait":
            wait_time = action.get("wait_seconds", 2)
            time.sleep(wait_time)
            return f"✓ Waited {wait_time} seconds"

        elif action_type == "done":
            return f"✓ Task complete! {action.get('reasoning')}"

        return f"Unknown action: {action_type}"

    except Exception as e:
        return f"Vision analysis failed: {str(e)}"


def execute_computer_workflow(task: str, max_steps: int = 10) -> str:
    """Execute a multi-step workflow with vision guidance"""
    try:
        results = [f"Starting workflow: {task}\n"]

        for step in range(1, max_steps + 1):
            result = analyze_screen_and_act(task)
            results.append(f"Step {step}: {result}")

            if "complete" in result.lower() or "failed" in result.lower():
                break

            time.sleep(3)

        return "\n".join(results)

    except Exception as e:
        return f"Workflow execution failed: {str(e)}"