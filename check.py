import inspect
from google.genai import types

def test():
    print("LiveClientRealtimeInput type hints:")
    import typing
    hints = typing.get_type_hints(types.LiveClientRealtimeInput)
    for k, v in hints.items():
        print(f"{k}: {v}")

    print("\nLiveClientContent type hints:")
    hints = typing.get_type_hints(types.LiveClientContent)
    for k, v in hints.items():
        print(f"{k}: {v}")
        
    print("\nLiveClientToolResponse type hints:")
    try:
        hints = typing.get_type_hints(types.LiveClientToolResponse)
        for k, v in hints.items():
            print(f"{k}: {v}")
    except Exception as e:
        print(f"No LiveClientToolResponse: {e}")

if __name__ == "__main__":
    test()
