var BASE = "http://api.example.com"

function login(u, p, cb) {
    var xhr = new XMLHttpRequest()
    xhr.open("POST", BASE + "/login")
    xhr.setRequestHeader("Content-Type", "application/json")
    xhr.onload = function() {
        if (xhr.status == 200) {
            var res = JSON.parse(xhr.responseText)
            cb(null, res.token)
        } else {
            cb("login failed", null)
        }
    }
    xhr.onerror = function() { cb("network error", null) }
    xhr.send(JSON.stringify({user: u, pass: p}))
}

function getItems(tok, cb) {
    var xhr = new XMLHttpRequest()
    xhr.open("GET", BASE + "/items")
    xhr.setRequestHeader("Authorization", "Bearer " + tok)
    xhr.onload = function() {
        if (xhr.status == 200) {
            var items = JSON.parse(xhr.responseText)
            var result = []
            for (var i = 0; i < items.length; i++) {
                if (items[i].active == true) {
                    result.push(items[i])
                }
            }
            cb(null, result)
        } else {
            cb("fetch failed", null)
        }
    }
    xhr.onerror = function() { cb("network error", null) }
    xhr.send()
}

function processAndDisplay(u, p) {
    login(u, p, function(err, tok) {
        if (err) { console.log("Error: " + err); return }
        getItems(tok, function(err2, items) {
            if (err2) { console.log("Error: " + err2); return }
            var total = 0
            for (var j = 0; j < items.length; j++) {
                total = total + items[j].price
            }
            var avg = total / items.length
            console.log("avg price: " + avg)
            for (var k = 0; k < items.length; k++) {
                if (items[k].price > avg) {
                    console.log(items[k].name + " is above average")
                }
            }
        })
    })
}

processAndDisplay("admin", "secret123")
