
"""Handles Wordle player statistics and leaderboard."""



import json

from concurrent.futures import ThreadPoolExecutor 


class profileNode:
    def __init__(self,profile):
        self.profile= profile
        self.left= None
        self.right= None
class leaderboardBST:
    #search for player profile by username alphabetically
    def __init__(self ):
        self.root=None
    def find(self,username):    
        current=self.root
        while current: # while on current profile
            if username==current.profile["username"]:
                return current.profile# return profile if proper username
            elif username<current.profile["username"]:# else if username is not right keep moving
                current=current.left
            else:
                current=current.right
        return None

    def insert(self,profile):
        def insertTwo(node,profile):# recursive insert
            if node is None:
                return profileNode(profile)# if node is none, create a new profile there
            if profile["username"]< node.profile["username"]:
                node.left= insertTwo(node.left,profile)
            elif profile["username"]> node.profile["username"]:
                node.right= insertTwo(node.right,profile)# sorts alphabetically
            else:
                node.profile=profile# just updates profile if it already exists
            return node# returns it

        self.root= insertTwo(self.root,profile)# updates branches in root

    def addToList(self):
        result=[]#creates list of results
        def inOrder(node):
            if node:
                inOrder(node.left)
                result.append(node.profile)
                inOrder(node.right) # sorts in  by putting all earlier names, the result name, and later order.
        inOrder(self.root)#actually calls the method
        return result#returns result list


class StatsManager:
    def __init__(self, filename="profiles.json"):
        self.filename = filename
        self.bst = leaderboardBST()# changes to binary search stree
        self.load_stats()

    def load_stats(self):
        """Load player statistics from JSON."""
        try:
            with open(self.filename, "r") as file:
                data= json.load(file)
                for profile in data:
                    self.bst.insert(profile)
            

        except (FileNotFoundError, json.JSONDecodeError):
            self.bst=leaderboardBST()

    def save_stats(self):
        """Save player statistics to JSON."""
        with open(self.filename, "w") as file:
            json.dump(self.bst.addToList(), file, indent=4)

    def record_profile(self, username, attempts, won):
        """Record a player's game result."""

        user_profile = self.bst.find(username)


        if user_profile is None:
            user_profile = {
                "username": username,
                "games_played": 0,
                "games_won": 0,
                "attempts_used": 0
            }
            self.bst.insert(user_profile)

        user_profile["games_played"] += 1

        if won:
            user_profile["games_won"] += 1
            if user_profile["attempts_used"] == 0 or attempts < user_profile["attempts_used"]:
                user_profile["attempts_used"] = attempts

        self.save_stats()

    def recursive_bubble_sort(self, profiles, n=None):
        """Sort profiles by best winning attempts."""

        if n is None:
            n = len(profiles)

        if n <= 1:
            return profiles

        for i in range(n - 1):
            left = self.get_attempts_used(profiles[i])
            right = self.get_attempts_used(profiles[i + 1])

            if left > right:
                profiles[i], profiles[i + 1] = (
                    profiles[i + 1],
                    profiles[i]
                )

        return self.recursive_bubble_sort(profiles, n - 1)

    def get_attempts_used(self, profile):
        """Place players without a win at the bottom of the leaderboard."""

        best = profile.get("attempts_used", 0)

        if best == 0:
            return 99

        return best


    # Alias to support the original class name used by teammates.
statsManager = StatsManager
