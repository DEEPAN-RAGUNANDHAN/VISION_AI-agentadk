import pyautogui
import time
from PIL import Image
import google.generativeai as genai
import os
import base64
from io import BytesIO

# Configure Gemini
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))


class VisionController:
    """Vision-guided computer control using Gemini Vision"""

    def __init__(self):
        self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
        self.screen_width, self.screen_height = pyautogui.size()

    def take_screenshot(self):
        """Take screenshot and return PIL Image"""
        screenshot = pyautogui.screenshot()
        return screenshot

    def analyze_screen(self, task_description: str, screenshot=None):
        """Use Gemini Vision to analyze screen and suggest next action"""
        if screenshot is None:
            screenshot = self.take_screenshot()

        prompt = f"""
You are a computer control AI. Analyze this screenshot and determine the NEXT SINGLE ACTION to accomplish this task:

TASK: {task_description}

Your screen resolution is {self.screen_width}x{self.screen_height}.

Respond in this EXACT JSON format (no other text):
{{
  "action": "click" | "type" | "scroll" | "press_key" | "done" | "failed",
  "x": pixel_x_coordinate (for click),
  "y": pixel_y_coordinate (for click),
  "text": "text to type" (for type action),
  "key": "key_name" (for press_key action),
  "scroll_amount": number (for scroll action),
  "reasoning": "why this action",
  "next_step": "what comes after this"
}}

IMPORTANT:
- Give pixel coordinates relative to the ENTIRE SCREEN (0,0 is top-left)
- Be precise with coordinates
- Only suggest ONE action at a time
- If task is complete, use "done"
- If task is impossible, use "failed"
"""

        try:
            response = self.model.generate_content([prompt, screenshot])
            return response.text
        except Exception as e:
            return f'{{"action": "failed", "reasoning": "Vision analysis failed: {str(e)}"}}'

    def execute_action(self, action_json: str):
        """Execute the action suggested by vision model"""
        import json

        # Parse JSON response
        try:
            # Extract JSON from potential markdown code blocks
            if "```json" in action_json:
                action_json = action_json.split("```json")[1].split("```")[0].strip()
            elif "```" in action_json:
                action_json = action_json.split("```")[1].split("```")[0].strip()

            action = json.loads(action_json)
        except json.JSONDecodeError as e:
            return f"Failed to parse action: {str(e)}"

        action_type = action.get("action")

        if action_type == "click":
            x, y = action.get("x"), action.get("y")
            if x and y:
                pyautogui.click(x, y)
                time.sleep(1)
                return f"Clicked at ({x}, {y}). Reasoning: {action.get('reasoning')}"

        elif action_type == "type":
            text = action.get("text")
            if text:
                pyautogui.write(text, interval=0.05)
                time.sleep(0.5)
                return f"Typed: {text}"

        elif action_type == "press_key":
            key = action.get("key")
            if key:
                pyautogui.press(key)
                time.sleep(0.5)
                return f"Pressed key: {key}"

        elif action_type == "scroll":
            amount = action.get("scroll_amount", 0)
            pyautogui.scroll(amount)
            time.sleep(0.5)
            return f"Scrolled: {amount}"

        elif action_type == "done":
            return f"Task completed! {action.get('reasoning')}"

        elif action_type == "failed":
            return f"Task failed: {action.get('reasoning')}"

        return "Unknown action type"

    def execute_workflow(self, task: str, max_steps: int = 10):
        """Execute a multi-step workflow with vision guidance"""
        results = []

        for step in range(max_steps):
            # Take screenshot
            screenshot = self.take_screenshot()

            # Analyze and get next action
            action_json = self.analyze_screen(task, screenshot)
            results.append(f"Step {step + 1}: Analyzing...")

            # Execute action
            result = self.execute_action(action_json)
            results.append(f"Step {step + 1}: {result}")

            # Check if done or failed
            if "completed" in result.lower() or "failed" in result.lower():
                break

            # Wait before next step
            time.sleep(2)

        return "\n".join(results)