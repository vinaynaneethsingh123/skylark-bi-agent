import requests
import os

API_KEY = os.getenv("MONDAY_API_KEY")  # Better practice

def fetch_monday_data(board_id):
    url = "https://api.monday.com/v2"

    query = f"""
    query {{
      boards(ids: {board_id}) {{
        name
        items_page {{
          items {{
            name
            column_values {{
              id
              text
            }}
          }}
        }}
      }}
    }}
    """

    try:
        response = requests.post(
            url,
            json={"query": query},
            headers={"Authorization": API_KEY}
        )

        data = response.json()

        if "errors" in data:
            raise Exception(data["errors"])

        items = data["data"]["boards"][0]["items_page"]["items"]

        parsed_data = []
        for item in items:
            row = {"name": item["name"]}
            for col in item["column_values"]:
                row[col["id"]] = col["text"]
            parsed_data.append(row)

        return parsed_data

    except Exception as e:
        print("Error fetching monday data:", e)
        return []