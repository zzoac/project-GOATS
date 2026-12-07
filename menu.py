""" Wordle TUI Menu for Milestone 2
Including:
- Terminal menu with classes
- JSON settings implementation
- Recursive Menu navigation
- Difficulty and attempts option
"""

import json
import os
import socket       
import subprocess   
import sys           
import time        
from game import play_game
from stats_manager import StatsManager

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PORT = 5000

class WordleMenu:
    """Controls terminal menu and settings"""

    def __init__(self, settings_file="settings.json", tracker=None):
        self.settings_file = settings_file
        self.tracker = tracker
        self.running = True
        self.attempts = 6
        self.difficulty = "Normal"

        
        self.load_settings()

        #Menu structure for recursive navigation
        self.menu_options = {
            "Settings": {
                "Difficulty": ["Easy", "Normal", "Hard"],
                "Attempts": ["4", "6", "8"]
            },
        }

        #Main Menu

    def display_menu(self):
            """Displays main menu"""

            print("\n=====================================")
            print("          Welcome to WORDLE")
            print("=======================================")
            print("  1. Start New Game (single player)")
            print("  2. Host Multiplayer Game")
            print("  3. Join Multiplayer Game")
            print("  4. Resume Saved Game")
            print("  5. Instructions")
            print("  6. Settings")
            print("  7. Exit")

    def run(self):
            """Runs main menu until the user quits"""

            while self.running:

                self.display_menu()

                choice = input("\nEnter your choice: ").strip()

                if choice == "1":
                    self.start_game()

                elif choice == "2":
                    self.host_game()      # start a server + play on it

                elif choice == "3":
                    self.join_game()    

                elif choice == "4":
                    self.resume_game()

                elif choice == "5":
                    self.show_instructions()

                elif choice == "6":
                    self.open_settings()

                elif choice == "7":
                    self.save_settings()
                    print("Thanks for playing Wordle!")
                    self.running = False

                else:
                    print("Invalid choice. Please select 1-7.")


        # Wordle game implemented inside function
    def start_game(self):
            """Start a new game."""

            print("\nStarting a new Wordle game...")
            print("Difficulty:", self.difficulty)
            print("Attempts:", self.attempts)

            # Timi: provide the selected difficulty for hint limits.
            play_game(self.attempts, self.tracker, self.difficulty)
        # Game file connected


    def resume_game(self):
            """Resume a previously saved game."""

            print("\nResume Saved Game")

            if os.path.exists("save_game.json"):
                print("A saved game was found.")
                print("Connect your group's load-game function here.")
            else:
                print("No saved game was found.")


        # Instructions

    def show_instructions(self):
            """Display instructions for Wordle."""

            print("\n========== INSTRUCTIONS ==========")
            print("1. Guess the hidden five-letter word.")
            print("2. You have a limited number of attempts.")
            print("3. Green means the letter is correct.")
            print("4. Yellow means the letter is in the word")
            print("   but in the wrong position.")
            print("5. White means the letter is not in the word.")
            print("======================================")

            input("\nPress Enter to return to the menu.")


        #Settings
    def open_settings(self):
            """Open the settings menu."""

            settings_menu = {
        "1": ("Game Settings", {
            "1": ("Difficulty", self.change_difficulty),
            "2": ("Number of Attempts", self.change_attempts),
            "3": ("Save Settings", self.save_settings),
            "4": ("Return", None)
        }),
        "2": ("Return to Main Menu", None)
    }
            self.recursive_menu(settings_menu)

    
    def recursive_menu(self, options, depth=0):
        """Display and navigate a menu recursively."""

        while True:

            print("\n" + "  " * depth + "Settings Menu")

            for key, option in options.items():
                print("  " * depth + key + ". " + option[0])

            choice = input("\nEnter your choice: ").strip()

            if choice not in options:
                print("Invalid choice.")
                continue

            selected_option = options[choice]
            action = selected_option[1]

            # Return to the previous menu
            if action is None:
                return

            # If the option contains another menu, call recursively
            elif isinstance(action, dict):
                self.recursive_menu(action, depth + 1)

                # Otherwise, execute the selected function
            else:
                action()

    def ask_name(self):
        """Keep asking until the player gives a usable name."""
        while True:
            name = input("Your name: ").strip()  
            if name and " " not in name:
                return name
            print("Name can't be empty or contain spaces.")

    
    def ask_port(self):
       
        while True:
            raw = input(f"Port (Enter for {DEFAULT_PORT}): ").strip()
            if not raw:                     
                return DEFAULT_PORT
           
            if raw.isdigit() and 1024 <= int(raw) <= 65535:
                return int(raw)
            print("Enter a number between 1024 and 65535.")

   
    def get_local_ip(self):
       
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                return s.getsockname()[0]    
        except OSError:
            return "127.0.0.1"               

    
    def wait_for_server(self, port, proc, timeout=5.0):
       
        deadline = time.time() + timeout
        while time.time() < deadline:
            
            if proc.poll() is not None:
                return False
            try:
                
                with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                    return True
            except OSError:
                time.sleep(0.2)              
        return False

    
    def run_client(self, host, port, name):
        
        print("\nCommands: /start  /board  /categories  /suggest [category]  /quit")
        
        try:
            subprocess.run([
                sys.executable, os.path.join(BASE_DIR, "client.py"),
                "--host", host, "--port", str(port), "--name", name,
            ])
        except KeyboardInterrupt:
            pass    
    
    def host_game(self):
        
        print("\n--- Host Multiplayer Game ---")
        name = self.ask_name()
        port = self.ask_port()

        
        server = subprocess.Popen([
            sys.executable, os.path.join(BASE_DIR, "server.py"),
            "--host", "0.0.0.0", "--port", str(port),
            "--attempts", str(self.attempts),
        ])
        
        try:
            if not self.wait_for_server(port, server):
                print("Could not start the server (is that port already in use?).")
                return

            print(f"\nServer running with {self.attempts} attempts per player.")
            print(f"Other players join with: {self.get_local_ip()}  port {port}")

           
            self.run_client("127.0.0.1", port, name)
        finally:
            
            server.terminate()
            try:
                server.wait(timeout=3)
            except subprocess.TimeoutExpired:
                server.kill()
            print("Server stopped.")

    
    def join_game(self):
        
        print("\n--- Join Multiplayer Game ---")
       
        host = input("Host address (Enter for 127.0.0.1): ").strip() or "127.0.0.1"
        port = self.ask_port()
        name = self.ask_name()

       
        try:
            with socket.create_connection((host, port), timeout=3):
                pass     
        except OSError:
            print(f"Could not reach a server at {host}:{port}.")
            return

        self.run_client(host, port, name)

    
   

      
           

    def change_difficulty(self):
            

            difficulty_options = {
            "1": "Easy",
            "2": "Normal",
            "3": "Hard"
        }

            print("\nSelect Difficulty:")
            print("1. Easy")
            print("2. Normal")
            print("3. Hard")

            choice = input("Choice: ").strip()

            if choice in difficulty_options:
                self.difficulty = difficulty_options[choice]

           
                if self.difficulty == "Easy":
                    self.attempts = 8
                elif self.difficulty == "Normal":
                    self.attempts = 6
                elif self.difficulty == "Hard":
                    self.attempts = 4

                print("Difficulty updated:", self.difficulty)
                print("Attempts:", self.attempts)

            else:
                print("Invalid difficulty.")
    def change_attempts(self):
        """Allow the player to customize attempts."""

        print("\nAvailable attempts: 4, 6, 8")
        print("\nAttempts are determined by difficulty.")
        print("Easy: 8 attempts")
        print("Normal: 6 attempts")
        print("Hard: 4 attempts")

        print(f"\nYour current difficulty is {self.difficulty}.")
        print(f"You currently have {self.attempts} attempts.")


    # JSON file I/O
    def save_settings(self):
        """Save settings to a JSON file."""

        settings = {
            "attempts": self.attempts,
            "difficulty": self.difficulty
        }

        try:
            with open(self.settings_file, "w") as file:
                json.dump(settings, file, indent=4)

            print("Settings saved successfully.")

        except OSError:
            print("Unable to save settings.")

    def load_settings(self):
        """Load settings from a JSON file."""

        if not os.path.exists(self.settings_file):
            return

        try:
            with open(self.settings_file, "r") as file:
                settings = json.load(file)

            self.attempts = settings.get("attempts", self.attempts)
            self.difficulty = settings.get(
                "difficulty", self.difficulty
            )

            print("Settings loaded successfully.")

        except (OSError, json.JSONDecodeError):
            print("Could not load settings. Using defaults.")


