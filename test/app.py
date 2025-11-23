from pymongo import MongoClient

uri = "mongodb+srv://abdulahad:testing123@cluster0.ahgqe3g.mongodb.net/"

try:
    client = MongoClient(uri)
    client.admin.command("ping")
    print("MongoDB connection successful! 🎉")
except Exception as e:
    print("MongoDB connection failed ❌")
    print(e)
