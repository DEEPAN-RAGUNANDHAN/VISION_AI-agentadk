# Zenthra

**An AI assistant that remembers what you tell it, looks at your screen, and clicks and types to get a task done.**

Zenthra (called "Zentra" inside the code) is built with Google's [Agent Development Kit](https://github.com/google/adk-python) and Gemini. You type a request in plain words. The agent picks from 32 tools: some answer you directly, and some take over the mouse and keyboard on your own Windows PC.

[Try a small sample in the browser](https://deepan-ragunandhan.deepan-portfolio.workers.dev/#p2). It runs on a pretend desktop with simple rules in place of Gemini.

## What it can do

| Area | Examples |
|---|---|
| Memory | Remembers your name, work, allergies, likes and birthday, sorted by type and importance |
| Tasks | Adds tasks with a due date, lists them and marks them done |
| Notes | Creates, reads, lists and adds to text files |
| Web | Searches with DuckDuckGo, looks up the weather, tells the time, does sums |
| Email | Reads recent Gmail messages, counts unread ones and sends email |
| Computer control | Clicks, types, scrolls, presses keys, opens apps and websites, takes screenshots |
| Screen-guided tasks | Works through a task one step at a time by looking at the screen |

## How a screen-guided task works

```mermaid
flowchart LR
  A[Your request] --> B[Take a screenshot]
  B --> C[Gemini picks one next action]
  C --> D[Click, type, scroll, press a key or wait]
  D --> E{Done?}
  E -- No --> B
  E -- Yes --> F[Report back]
```

- Gemini replies with one action at a time as JSON, for example a click with its screen position.
- A task stops when Gemini says it is done, when a step fails, or after 10 steps.
- Screenshots are sent at most once every 5 seconds.

## Files

| File | What it does |
|---|---|
| `zenthra/agent.py` | The agent: its instructions and its list of tools |
| `zenthra/tools.py` | All 32 tools |
| `zenthra/memory/storage.py` | Saves memories, tasks and preferences in a local SQLite file |
| `zenthra/vision_control.py` | An earlier version of the screen loop. The agent does not use it |

## Run it

You need Windows, Python 3.11 or newer and a [Gemini API key](https://aistudio.google.com/apikey).

1. Install the libraries:

   ```powershell
   pip install google-adk google-generativeai duckduckgo-search google-auth-oauthlib google-api-python-client pyautogui pygetwindow pillow
   ```

2. Put your key in `zenthra/.env` on your own computer. Never commit a real key.

3. Start it from the main folder of this repository. The first line lets Python find `tools.py`:

   ```powershell
   $env:PYTHONPATH = "zenthra"
   adk web
   ```

4. Open the address it prints and choose `zenthra`.

Email is optional. It needs a Google Cloud OAuth file named `credentials.json` in the main folder, and it asks you to sign in the first time.

## Before you run it

- **It really controls your computer.** Close anything private or important first. To stop it, push the mouse into a corner of the screen.
- **It is told to ask before risky actions, but nothing in the code enforces that.** Watch it while it works.
- **Screenshots go to Google.** Screen-guided tasks send a picture of your whole screen to Gemini.
- **Your data stays in local files.** Memories, notes, chats and sign-in files are listed in `.gitignore` so they are not uploaded by accident.

## Known limits

- The code names older Gemini models. `gemini-1.5-flash`, used for reading the screen in `tools.py`, is no longer in Google's model list, so replace it with a [current model](https://ai.google.dev/gemini-api/docs/models) first. Google now sends `gemini-2.5-flash`, used in `agent.py`, to a newer model.
- The YouTube shortcut clicks fixed screen positions, so it can miss on other screen sizes.
- It works on Windows only, because apps and websites are opened with the Windows `start` command.

## Author

Deepan Ragunandhan: [portfolio](https://deepan-ragunandhan.deepan-portfolio.workers.dev) and [GitHub](https://github.com/DEEPAN-RAGUNANDHAN)

Made for learning and research.
