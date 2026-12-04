from collections import Counter
import json
from ..database import db, lock_active_call, now

def finish(call_id):
    from ..agents.nodes import local_interpret
    with db() as con:
        if not lock_active_call(con, call_id):
            return False
        lead = con.execute("SELECT * FROM leads WHERE call_id=?",(call_id,)).fetchone()
        messages = [row["content"] for row in con.execute(
            "SELECT content FROM messages WHERE call_id=? AND role='user' ORDER BY id", (call_id,))]
        details = json.loads(lead["details"]) if lead else {}
        observations = [local_interpret(text) for text in messages]
        counts = Counter(item["sentiment"] for item in observations if item["sentiment"] != "neutral")
        sentiment = counts.most_common(1)[0][0] if counts else "neutral"
        objections = sorted({ob for item in observations for ob in item["objections"]})
        summary = "; ".join(f"{k.capitalize()}: {v}" for k,v in details.items())
        summary = summary or (f"Customer discussed: {messages[0][:240]}" if messages else "No customer message was captured.")
        outcome = "Qualified lead" if lead and lead["score"] >= 45 else "Discovery" if messages else "No customer response"
        action = "Follow up on customer requirements." if messages else "No follow-up required."
        con.execute("INSERT OR REPLACE INTO call_analysis VALUES(?,?,?,?,?,?)",
                    (call_id,summary,sentiment,json.dumps(objections),outcome,action))
        con.execute("UPDATE calls SET ended=? WHERE id=?",(now(),call_id))
        return True
