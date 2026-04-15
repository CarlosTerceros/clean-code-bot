import json, os, requests

class App:
    def __init__(self):
        self.data = []
        self.db = []
        self.log = []

    def doStuff(self, u, p):
        if u == "" or p == "":
            print("bad")
            return None
        h = {"Content-Type": "application/json"}
        r = requests.post("http://api.example.com/login", headers=h, json={"user": u, "pass": p})
        if r.status_code == 200:
            t = r.json()["token"]
            self.log.append(u + " logged in")
            return t
        else:
            self.log.append("fail " + u)
            return None

    def getData(self, t, id):
        h = {"Authorization": "Bearer " + t}
        r = requests.get("http://api.example.com/items/" + str(id), headers=h)
        if r.status_code == 200:
            d = r.json()
            self.data.append(d)
            self.db.append(d)
            return d
        return None

    def save(self, filename):
        f = open(filename, "w")
        json.dump(self.db, f)
        f.close()

    def load(self, filename):
        f = open(filename, "r")
        c = json.load(f)
        for i in c:
            self.db.append(i)
        f.close()

    def report(self):
        x = 0
        for i in self.db:
            if i["price"] > 100:
                x = x + 1
        pct = (x / len(self.db)) * 100
        print("Items above 100: " + str(x) + " (" + str(pct) + "%)")
        for l in self.log:
            print(l)

a = App()
tok = a.doStuff("admin", "secret123")
a.getData(tok, 1)
a.getData(tok, 2)
a.save("output.json")
a.report()
