from room import Room, ClueBag
mansion = Room("저택", "1004")
bag = ClueBag()
print(mansion.check("1004"))
bag.put("열쇠")
print(bag)   

# uv run python main.py