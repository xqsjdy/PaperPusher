from flask import Flask,jsonify,request
from core.database import Database

app = Flask(__name__)

@app.route("/api/hello")
def hello():
    return jsonify({"message":"论文推送器api已启动"})

@app.route("/api/papers/today")
def get_today_papers():
    direction = request.args.get('direction',"")
    if not direction:
        return jsonify({"error": "缺少direction参数"}),400
    db = Database()
    rows = db.get_today_pushed_by_direction(direction)
    db.conn.close()

    papers = []
    for row in rows:
        papers.append({
            "id":row[0],
            "title":row[1],
            "authors":row[2],
            "abstract":row[3],
            "url":row[4],
            "source":row[5],
            "direction":row[6],
            "push_date":row[7],
            "is_favorite":row[8],
        })
    return jsonify({"count":len(papers),"papers":papers})

if __name__ == "__main__":
    app.run(debug=True)