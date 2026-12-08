class Room:
    def __init__(self, theme, password):
        self.theme = theme
        self.password = password
        self.tries = 0

    def check(self, answer):
        self.tries += 1
        if answer == self.password:
            return "철컥! 문이 열렸다"
        return f"삐빅, 틀렸습니다 ({self.tries}번째 시도)"

class ClueBag:
    def __init__(self):
        self.clues = []

    def __str__(self):
        return f"단서 가방 : {self.clues} ({len(self.clues)}개)"

    def put(self, clue):
        self.clues.append(clue)
        return len(self.clues)
