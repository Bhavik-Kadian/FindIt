

import csv
from datetime import datetime, date

LOST_FILE = "lost_items.csv"
FOUND_FILE = "found_items.csv"
RETURNS_FILE = "returns.csv"
REPORT_FILE = "report.txt"
CHART_FILE = "lost_items_chart.png"
FIELDS = ["item_id", "item_name", "category", "colour", "description",
          "location", "date", "person_name", "contact", "status"]
RETURN_FIELDS = ["return_id", "lost_id", "found_id", "item_name",
                 "owner_name", "return_date"]


CATEGORIES = ("Electronics", "ID/Documents", "Wallet/Purse", "Keys",
              "Bottle/Tiffin", "Bag", "Books/Stationery",
              "Clothing/Accessory", "Other")
COLOURS = ("Black", "White", "Blue", "Red", "Green", "Grey/Silver",
           "Brown", "Multicolour", "Other")
LOCATIONS = ("Library", "Academic Block", "Cafeteria", "Hostel",
             "Sports Complex", "Auditorium", "Parking/Bus Stop", "Other")


COMMON_WORDS = {"a", "an", "the", "and", "with", "without", "of", "in",
                "on", "at", "near", "my", "it", "is", "has", "for", "to",
                "was", "lost", "found", "item"}

MIN_SCORE = 50      
STRONG_SCORE = 80   
UNCLAIMED_DAYS = 30  



def load_items(filename):
   
    items = []
    try:
        with open(filename, "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                items.append(row)
    except FileNotFoundError:
        pass          
    return items


def save_items(filename, items, fields=FIELDS):
    
    with open(filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(items)


def generate_id(prefix, items):
   
    return prefix + str(len(items) + 1).zfill(3)



def get_text(prompt):
   
    while True:
        text = input(prompt).strip()
        if text != "":
            return text
        print("  ! This field cannot be empty.")


def choose_option(title, options):
   
    print(title)
    for i in range(len(options)):
        print(f"   {i + 1}. {options[i]:<20}", end="")
        if (i + 1) % 3 == 0:         
            print()
    if len(options) % 3 != 0:
        print()
    while True:
        choice = input("  Enter option number: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(options):
            return options[int(choice) - 1]
        print(f"  ! Please enter a number from 1 to {len(options)}.")


def get_valid_date(prompt):
    
    while True:
        text = input(prompt).strip()
        try:
            day = datetime.strptime(text, "%d-%m-%Y").date()
        except ValueError:
            print("  ! Invalid date. Use DD-MM-YYYY, e.g. 15-09-2026.")
            continue
        if day > date.today():
            print("  ! Date cannot be in the future.")
        else:
            return text


def get_phone(prompt):
   
    while True:
        phone = input(prompt).strip()
        if phone.isdigit() and len(phone) == 10:
            return phone
        print("  ! Contact number must have exactly 10 digits.")



def report_item(kind, items, filename, prefix):
   
    print(f"\n--- Report a {kind.lower()} item ---")
    item = {}
    item["item_id"] = generate_id(prefix, items)
    item["item_name"] = get_text("Item name: ")
    item["category"] = choose_option("Category:", CATEGORIES)
    item["colour"] = choose_option("Colour:", COLOURS)
    item["description"] = get_text("Short description (brand, marks): ")
    item["location"] = choose_option(f"Where was it {kind.lower()}?", LOCATIONS)
    item["date"] = get_valid_date(f"Date {kind.lower()} (DD-MM-YYYY): ")
    item["person_name"] = get_text("Your name: ")
    item["contact"] = get_phone("Contact number (10 digits): ")
    item["status"] = "Open"
    items.append(item)
    save_items(filename, items)
    print(f"Saved! {kind} item ID is {item['item_id']}.")
    return item



def extract_keywords(text):
    
    for symbol in ",.;:!?()'\"/":
        text = text.replace(symbol, " ")
    keywords = set()
    for word in text.lower().split():
        if word not in COMMON_WORDS and len(word) > 1:
            keywords.add(word)
    return keywords


def days_between(first_date, second_date):
    
    d1 = datetime.strptime(first_date, "%d-%m-%Y").date()
    d2 = datetime.strptime(second_date, "%d-%m-%Y").date()
    return (d2 - d1).days


def calculate_match_score(lost, found):
  
   
    if lost["category"] != found["category"]:
        return 0, ["different category"]
    
    gap = days_between(lost["date"], found["date"])
    if gap < 0:
        return 0, ["found before the loss date"]

    score = 30
    reasons = ["same category (+30)"]
    if lost["colour"] == found["colour"] and lost["colour"] != "Other":
        score = score + 25
        reasons.append("same colour (+25)")
    if lost["location"] == found["location"] and lost["location"] != "Other":
        score = score + 20
        reasons.append("same location (+20)")

    if gap <= 1:
        date_points = 15
    elif gap <= 3:
        date_points = 10
    elif gap <= 7:
        date_points = 5
    else:
        date_points = 0
    if date_points > 0:
        score = score + date_points
        reasons.append(f"date gap {gap} day(s) (+{date_points})")

    lost_words = extract_keywords(lost["item_name"] + " " + lost["description"])
    found_words = extract_keywords(found["item_name"] + " " + found["description"])
    common = lost_words & found_words             
    if len(common) > 0:
        word_points = min(len(common) * 5, 10)
        score = score + word_points
        reasons.append(f"common words: {', '.join(sorted(common))} (+{word_points})")
    return score, reasons


def get_score(match):
   
    return match[0]


def find_matches(lost_items, found_items):
    
    lost_id = input("Enter lost item ID (e.g. L001): ").strip().upper()
    lost = None
    for item in lost_items:
        if item["item_id"] == lost_id and item["status"] == "Open":
            lost = item
    if lost is None:
        print(f"  ! No open lost item with ID {lost_id}.")
        return

    matches = []
    for found in found_items:
        if found["status"] == "Open":
            score, reasons = calculate_match_score(lost, found)
            if score >= MIN_SCORE:
                matches.append((score, found, reasons))

    if len(matches) == 0:
        print("No likely match found yet. Please check again later.")
        return

    matches.sort(key=get_score, reverse=True)     
    print(f"\nTop matches for {lost['item_id']} - {lost['item_name']} "
          f"({lost['colour']}, {lost['location']}, lost {lost['date']}):")
    rank = 0
    for score, found, reasons in matches[:3]:
        rank = rank + 1
        if score >= STRONG_SCORE:
            label = "Strong match"
        else:
            label = "Possible match"
        print(f"\n #{rank} {found['item_id']}  {found['item_name']} | {found['colour']} | "
              f"{found['location']} | found {found['date']}")
        print(f"    Score: {score}/100  ->  {label}")
        for reason in reasons:
            print(f"      - {reason}")
        print(f"    Finder: {found['person_name']} ({found['contact']})")


def alert_possible_owners(found, lost_items):
   
    alert_given = False
    for lost in lost_items:
        if lost["status"] == "Open":
            score, reasons = calculate_match_score(lost, found)
            if score >= STRONG_SCORE:
                print(f"  >> Possible owner: {lost['item_id']} ({lost['item_name']}) "
                      f"reported by {lost['person_name']}, {lost['contact']}")
                print(f"     Match score {score}/100 - please inform the Lost & Found desk.")
                alert_given = True
    if not alert_given:
        print("  No strong match with existing lost reports yet.")



def show_items(title, items, keyword):
    
    print(f"\n{title}")
    print(f"{'ID':<5}{'Item':<15}{'Category':<19}{'Colour':<12}{'Location':<17}Date")
    count = 0
    for item in items:
        details = (item["item_name"] + " " + item["description"] + " " +
                   item["category"] + " " + item["location"]).lower()
        if item["status"] == "Open" and keyword in details:
            print(f"{item['item_id']:<5}{item['item_name']:<15}{item['category']:<19}"
                  f"{item['colour']:<12}{item['location']:<17}{item['date']}")
            count = count + 1
    if count == 0:
        print("  (no matching open items)")


def search_items(lost_items, found_items):
    keyword = input("Enter a keyword (or press Enter to list all): ").strip().lower()
    show_items("LOST ITEMS", lost_items, keyword)
    show_items("FOUND ITEMS", found_items, keyword)



def find_by_id(items, item_id):
    
    for item in items:
        if item["item_id"] == item_id:
            return item
    return None


def claim_item(lost_items, found_items, returns):
    
    print("\n--- Claim & Return ---")
    lost_id = input("Enter lost item ID (e.g. L001): ").strip().upper()
    found_id = input("Enter found item ID (e.g. F002): ").strip().upper()
    lost = find_by_id(lost_items, lost_id)
    found = find_by_id(found_items, found_id)

    if lost is None or lost["status"] != "Open":
        print(f"  ! No open lost item with ID {lost_id}.")
        return
    if found is None or found["status"] != "Open":
        print(f"  ! No open found item with ID {found_id}.")
        return
    if lost["category"] != found["category"]:
        print("  ! These items are in different categories. Return cancelled.")
        return
    score, reasons = calculate_match_score(lost, found)
    if score == 0:
        print("  ! The item was found before it was lost, so they cannot be the same.")
        return

    print(f"Lost : {lost['item_id']} {lost['item_name']} - {lost['person_name']} ({lost['contact']})")
    print(f"Found: {found['item_id']} {found['item_name']} - {found['location']}, {found['date']}")
    print(f"Match score: {score}/100")
    answer = input("Has the owner's identity been verified? (yes/no): ").strip().lower()
    if answer != "yes":
        print("Return cancelled. Items stay open.")
        return

    return_date = date.today().strftime("%d-%m-%Y")
    lost["status"] = "Returned"
    found["status"] = "Returned"
    record = {"return_id": generate_id("R", returns), "lost_id": lost_id,
              "found_id": found_id, "item_name": lost["item_name"],
              "owner_name": lost["person_name"], "return_date": return_date}
    returns.append(record)
    save_items(LOST_FILE, lost_items)
    save_items(FOUND_FILE, found_items)
    save_items(RETURNS_FILE, returns, RETURN_FIELDS)
    print(f"Done! {lost_id} and {found_id} marked as Returned (record {record['return_id']}).")



def count_by(items, key):
    
    counts = {}
    for item in items:
        counts[item[key]] = counts.get(item[key], 0) + 1
    return counts


def get_count(pair):
    
    return pair[1]


def show_chart(category_count):
    
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("  ! Matplotlib is not installed, so the chart cannot be drawn.")
        return
    names = list(category_count.keys())
    counts = list(category_count.values())
    plt.figure(figsize=(8, 4.5))
    plt.bar(names, counts, color="steelblue")
    plt.title("Lost items per category")
    plt.xlabel("Category")
    plt.ylabel("Number of lost items")
    plt.xticks(rotation=30, ha="right")
    plt.yticks(range(0, max(counts) + 1))
    plt.tight_layout()
    plt.savefig(CHART_FILE)
    print(f"Chart saved as {CHART_FILE}.")
    plt.show()


def generate_report(lost_items, found_items):
   
    total_lost = len(lost_items)
    total_found = len(found_items)
    returned = 0
    for item in lost_items:
        if item["status"] == "Returned":
            returned = returned + 1
    if total_lost > 0:
        recovery_rate = returned / total_lost * 100
    else:
        recovery_rate = 0.0

    category_count = count_by(lost_items, "category")
    location_count = count_by(lost_items, "location")
    top_places = sorted(location_count.items(), key=get_count, reverse=True)[:3]
    top_categories = sorted(category_count.items(), key=get_count, reverse=True)[:3]

    today_text = date.today().strftime("%d-%m-%Y")
    unclaimed = []
    for found in found_items:
        if found["status"] == "Open":
            age = days_between(found["date"], today_text)
            if age > UNCLAIMED_DAYS:
                unclaimed.append((found, age))

    lines = []
    lines.append("FINDIT - LOST & FOUND SUMMARY REPORT")
    lines.append(f"Generated on: {today_text}")
    lines.append("=" * 46)
    lines.append(f"{'Total lost reports':<26}: {total_lost}")
    lines.append(f"{'Total found reports':<26}: {total_found}")
    lines.append(f"{'Items returned to owners':<26}: {returned}")
    lines.append(f"{'Recovery rate':<26}: {recovery_rate:.1f}%")
    lines.append("")
    lines.append("Most commonly lost categories:")
    for name, count in top_categories:
        lines.append(f"  {name:<20}{count}")
    lines.append("")
    lines.append("Top 3 hotspot locations (lost items):")
    for name, count in top_places:
        lines.append(f"  {name:<20}{count}")
    lines.append("")
    lines.append(f"Found items unclaimed for more than {UNCLAIMED_DAYS} days:")
    if len(unclaimed) == 0:
        lines.append("  (none)")
    for found, age in unclaimed:
        lines.append(f"  {found['item_id']} {found['item_name']:<10} {found['location']:<17}"
                     f"found {found['date']} ({age} days)")

    print()
    for line in lines:
        print(line)
    with open(REPORT_FILE, "w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")
    print(f"\nReport saved in {REPORT_FILE}.")

    if total_lost > 0:
        answer = input("Draw bar chart of lost items per category? (yes/no): ").strip().lower()
        if answer == "yes":
            show_chart(category_count)



def main():
    lost_items = load_items(LOST_FILE)
    found_items = load_items(FOUND_FILE)
    returns = load_items(RETURNS_FILE)
    print("=" * 58)
    print("        FindIt - Campus Lost & Found System")
    print("=" * 58)
    print(f"Loaded {len(lost_items)} lost, {len(found_items)} found and "
          f"{len(returns)} returned records.")

    while True:
        print("\n------------------- MAIN MENU -------------------")
        print("1. Report a lost item")
        print("2. Report a found item")
        print("3. Search / view open items")
        print("4. Find matches for a lost item")
        print("5. Claim & return an item")
        print("6. Reports & analysis")
        print("7. Exit")
        choice = input("Enter your choice (1-7): ").strip()

        if choice == "1":
            report_item("Lost", lost_items, LOST_FILE, "L")
        elif choice == "2":
            new_item = report_item("Found", found_items, FOUND_FILE, "F")
            alert_possible_owners(new_item, lost_items)
        elif choice == "3":
            search_items(lost_items, found_items)
        elif choice == "4":
            find_matches(lost_items, found_items)
        elif choice == "5":
            claim_item(lost_items, found_items, returns)
        elif choice == "6":
            generate_report(lost_items, found_items)
        elif choice == "7":
            print("All records are saved in the CSV files. Goodbye!")
            break
        else:
            print("  ! Invalid choice. Please enter a number from 1 to 7.")


main()
