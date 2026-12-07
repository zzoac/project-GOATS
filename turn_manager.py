import threading
from collections import deque


class TurnManager:
    def __init__(self):
    
            self.waiting_players = deque()
            self.current_player = None
            self.turns_played = {}
            self.lock = threading.Lock()
    
    def add_player(self, username):
            with self.lock:
                if username in self.turns_played:
                    return False
    
                self.turns_played[username] = 0
                self.waiting_players.append(username)
    
                if self.current_player is None:
                    self._select_next_player()
    
                return True
    
    def _select_next_player(self):
            if not self.waiting_players:
                self.current_player = None
                return None
    
            best_index = min(
                range(len(self.waiting_players)),
                key=lambda i: self.turns_played[
                    self.waiting_players[i]
                ]
            )
    
            self.waiting_players.rotate(-best_index)
            self.current_player = self.waiting_players.popleft()
            self.waiting_players.rotate(best_index)
    
            return self.current_player
    
    def finish_turn(self, username, eligible_players):
            with self.lock:
                if username != self.current_player:
                    return False
    
                # Increase the player's turn count
                self.turns_played[username] += 1
                eligible = set(eligible_players)

                self.waiting_players = deque(
                player for player in self.waiting_players
                if player in eligible)
    
                # Put the player at the back of the queue
                if username in eligible:
                    self.waiting_players.append(username)
    
                # Select the next player
                self.current_player = None
                self._select_next_player()
    
                return True
    
    def get_current_player(self):
            with self.lock:
                return self.current_player
            
    def display_queue(self):
            with self.lock:
                print("Current player:", self.current_player)
                print("Waiting players:", list(self.waiting_players))

    def remove_player(self, username):
        with self.lock:
            if username not in self.turns_played:
                return False

        self.waiting_players = deque(
            player for player in self.waiting_players
            if player != username)

        if self.current_player == username:
            self.current_player = None

        del self.turns_played[username]

        if self.current_player is None:
            self._select_next_player()

        return True


    def clear(self):
        with self.lock:
            self.waiting_players.clear()
            self.turns_played.clear()
            self.current_player = None
    