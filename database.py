from typing import Dict, Optional, Any

class UserDatabase: #вместо настоящей бд
    def __init__(self):
        self.users: Dict[int, Dict] = {}
    
    def get_user(self, user_id: int):
        return self.users.get(user_id)
    
    def create_user(self, user_id: int, data: Dict):
        self.users[user_id] = data
    
    def update_user(self, user_id: int, updates: Dict):
        if user_id in self.users:
            self.users[user_id].update(updates)
        else:
            self.users[user_id] = updates
    
    def delete_user(self, user_id: int):
        if user_id in self.users:
            del self.users[user_id]

db = UserDatabase()