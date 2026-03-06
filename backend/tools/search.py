import os

MANUAL_PATH = os.path.join(os.path.dirname(__file__), "../../docs/inverter_manual.txt")

def search_manual(query: str) -> str:
    try:
        with open(MANUAL_PATH, "r") as f:
            sections = f.read().split("\n\n")
        
        query_words = query.lower().split()
        best_match = ""
        best_score = 0
        
        for section in sections:
            score = sum(1 for word in query_words if word in section.lower())
            if score > best_score:
                best_score = score
                best_match = section
        
        if best_match and best_score > 0:
            return best_match.strip()
        else:
            return "Section not found. Advise technician to consult physical documentation."
    
    except Exception as e:
        return f"Manual unavailable: {str(e)}"

if __name__ == "__main__":
    print(search_manual("capacitor discharge"))