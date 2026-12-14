import os

START_SEQUENCE = "\33[90m" #ANSI escape code for gray color
END_SEQUENCE = "\033[0m" #ANSI escape code to reset color

def log(text):
    if os.getenv("DEBUG") == "True":
        print(f"  {START_SEQUENCE}{text}{END_SEQUENCE}")