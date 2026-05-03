import pandas as pd

data = {
    "Name": ["John Doe", "Jane Smith", "Alice Johnson", "Bob Brown"],
    "Address": [
        "123 Maple St, GGN Sector 45",
        "456 Oak Ave, GGN Sector 21",
        "789 Pine Rd, GGN Sector 56",
        "101 Birch Ln, GGN Sector 14"
    ],
    "Phone": ["9876543210", "8765432109", "7654321098", "6543210987"]
}

df = pd.DataFrame(data)
df.to_excel("employees.xlsx", index=False)
print("employees.xlsx created successfully")
