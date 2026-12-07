
"""Handles Wordle player statistics and leaderboard."""



import json
import socket
from concurrent.futures import ThreadPoolExecutor 
from threading import Lock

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
        self.lock = Lock()
        self.executor = ThreadPoolExecutor(max_workers=2)
        self.bst = leaderboardBST()# changes to binary search stree
        self.load_stats()
        self.stats = self.getLeaderboard()

    def load_stats(self):
        """Load player statistics from JSON."""
        
        try:
            with open(self.filename, "r") as file:
                data= json.load(file)
                for profile in data:
                    self.bst.insert(profile)#pulls data from binary search tree
            

        except (FileNotFoundError, json.JSONDecodeError):
            self.bst=leaderboardBST()

    def save_stats(self):
        """Save player statistics to JSON."""
        
        with open(self.filename, "w") as file:
            json.dump(self.bst.addToList(), file, indent=4)#dumps all player info into bst
        self.stats = self.getLeaderboard()



    def record_profile(self, username, attempts, won):

        """Record a player's game result."""
        with self.lock: #makes sure only one thread can access the bst at a time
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
    
    def recordProfileAsync(self, username, attempts, won):
        return self.executor.submit(self.record_profile, username, attempts, won)#records player game asynchronously


    def rankChecking(self,p1,p2):
        p1Attempts=self.get_attempts_used(p1)
        p2Attempts=self.get_attempts_used(p2)#grabs attempts from p1 and p2

        if p1Attempts<p2Attempts:
            return True 
        if p2Attempts<p1Attempts:
            return False #checks if p1 is higher or not

        p1WinCount=p1.get("games_won",0)
        p2WinCount=p2.get("games_won",0)
        return p1WinCount>=p2WinCount#returns whether p1 is a higher win count or not


    def mergeSortProfiles(self,profiles):# merge sort recursively
        if len(profiles)<=1:
            return profiles

        mid=len(profiles)//2
        left=self.mergeSortProfiles(profiles[:mid])
        right=self.mergeSortProfiles(profiles[mid:])# grabs left and right side
        return self.merge(left,right)


    
    def merge(self,left,right):
        merged=[]# creates merged list
        i=0
        j=0
        while i<len(left) and j<len(right):
            if self.rankChecking(left[i], right[j]):# checks if i is higher
                merged.append(left[i])#appends it if i is higher
                i+=1
            else:
                merged.append(right[j])#otherwise appends j
                j+=1

        merged.extend(left[i:])
        merged.extend(right[j:])# keeps it as a single list instead of a list in a list
        return merged




    def getLeaderboard(self):
        with self.lock:
            snapshot = self.bst.addToList()
        return self.mergeSortProfiles(snapshot)#grabs leaderboard and returns it
    
    
    def recursive_bubble_sort(self, profiles, n=None):
        

        return self.mergeSortProfiles(profiles)

    def get_attempts_used(self, profile):
        """Place players without a win at the bottom of the leaderboard."""

        best = profile.get("attempts_used", 0)

        if best == 0:
            return 99

        return best

    
    def handleSocketMessages(self, input):
        parts=input.strip().split("/")# split message into command and arguments with slashes
        command=parts[0]
        if command=="RECORD_SCORE" and len(parts)==4:
            username=parts[1]
            attempts=int(parts[2])
            won=parts[3].lower()=="yes"
            self.record_profile(username,attempts,won)# save score to bst and json
            return f"score ok/ {username}"
        elif command=="get leaderboard":
            ranked=self.getLeaderboard()
            rows=[]
            # format top 10 ranked players into a string
            for index,profile in enumerate(ranked[:10]):
                rank= index+1
                rows.append(
                     f"{rank}. {profile['username']} (Best: {profile['attempts_used']}, Wins: {profile['games_won']})"
                )
            return "leaderboard data/"+";".join(rows)
        return "error/unknown leaderboard command"
    
    def handleJsonMessage(self, msg):
        """Handle JSON socket payloads from GameServer."""
        kind = msg.get("type")
        if kind == "record_score":
            username = msg.get("username", "").strip()
            attempts = int(msg.get("attempts", 0))
            won = bool(msg.get("won", False))
            self.recordProfileAsync(username, attempts, won)#save score off main thread using executor
            return {"type": "score_recorded", "username": username}
        elif kind == "leaderboard":
            return {"type": "leaderboard", "rows": self.getLeaderboard()}#return sorted leaderboard list
        return {"type": "error", "message": "unknown leaderboard command"}
    
def sendRequest(host,port,message):
    # open tcp socket and send a plain text command
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client_sock:
        client_sock.connect((host,port))
        client_sock.sendall(message.encode())
        return client_sock.recv(4096).decode()# return server reply

def sendJsonRequest(host, port, payload):
    """Send a JSON leaderboard message to GameServer and return its reply."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client_sock:
        client_sock.connect((host, port))
        client_sock.sendall((json.dumps(payload) + "\n").encode("utf-8"))#send newline delimited json message
        response_line = client_sock.makefile("r").readline()#parse json response
        return json.loads(response_line)

    # Alias to support the original class name used by teammates.
statsManager = StatsManager
