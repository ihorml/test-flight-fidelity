import json
import re

# Read the stage2 products
with open('/Users/bitown/projects/fidelity/first-flight/pipeline/stage2_products.json', 'r', encoding='utf-8') as f:
    products = json.load(f)

# Comprehensive translation mapping
translation_map = {
    # Main products
    "Кулон Трикветр з кельтським візерунками": "Celtic Triquetra Pendant",
    "Кулон Печатка Велеса": "Veles Seal Pendant",
    "Кулон Вовк (Fenrir) у рунічному колі": "Wolf (Fenrir) Pendant in Runic Circle",
    "Кулон Роди": "Rodi Pendant",
    "Кулон Символ пізнання": "Symbol of Knowledge Pendant",
    "Кулон Мудрості": "Wisdom Pendant",
    "Кулон Слав Звіра": "Slavic Beast Pendant",
    "Кулон Перуна": "Perun Pendant",
    "Кулон Святовита": "Svyatovit Pendant",
    "Обереги Русичі": "Slavic Amulets",
    "Кулон Радість": "Joy Pendant",
    "Обереґ Свастика": "Swastika Talisman",
    "Кулон Лучниця": "Archer Pendant",
    "Кулон Грифон": "Griffin Pendant",
    "Кулон Дракон": "Dragon Pendant",
    "Кулон Орел": "Eagle Pendant",
    "Кулон Змія": "Serpent Pendant",
}

def extract_ukrainian_name(full_name):
    """Extract the Ukrainian name from the full name string"""
    # Remove (sp-XXX) prefix
    name = re.sub(r'^\(sp-\d+\)\s*', '', full_name)
    # Remove (срібло, 925 проба) suffix
    name = re.sub(r'\s*\(срібло,\s*925\s*проба\)\s*$', '', name)
    return name.strip()

def translate_name(ukrainian_name):
    """Translate Ukrainian name to English"""
    # Check if we have a direct translation
    for uk, en in translation_map.items():
        if uk in ukrainian_name or ukrainian_name in uk:
            english = en
            break
    else:
        # Fallback: return as-is if no translation found
        english = ukrainian_name
    
    # Limit to 140 chars and add Sterling Silver 925
    max_len = 140 - len(" | Sterling Silver 925")
    if len(english) > max_len:
        english = english[:max_len].rstrip()
    
    english = english + " | Sterling Silver 925"
    return english

def parse_price(price_str):
    """Convert price from UAH to USD"""
    # Extract numeric value from "1390 грн"
    match = re.search(r'(\d+(?:[.,]\d{2})?)', price_str.replace(' ', ''))
    if match:
        uah = float(match.group(1).replace(',', '.'))
        usd = round(uah / 41, 2)
        return usd
    return None

def generate_description(ukrainian_name, id_str):
    """Generate a 3-5 sentence Etsy description"""
    descriptions = {
        "Трикветр": "This stunning Celtic Triquetra pendant embodies the interconnectedness of mind, body, and spirit. Handcrafted in sterling silver 925, each piece captures the ancient Celtic symbol's eternal significance. A perfect gift for those who appreciate Celtic heritage and timeless spiritual symbolism.",
        "Печатка Велеса": "Honor the Slavic deity Veles with this exquisite seal pendant. Crafted in sterling silver 925, it represents prosperity, wisdom, and earthly blessings. An ideal gift for those connecting with Slavic heritage and ancient traditions.",
        "Вовк": "This Wolf (Fenrir) pendant in the runic circle captures Nordic and Slavic mythology. Made from premium sterling silver 925, it symbolizes strength, independence, and spiritual power. A meaningful gift for mythology enthusiasts.",
        "Роди": "This symbol of the Slavic goddess Rodi celebrates motherhood, fertility, and protection. Expertly crafted in sterling silver 925, it carries deep cultural significance. Perfect for honoring family heritage and feminine strength.",
        "Перуна": "Dedicated to the mighty god Perun, this pendant embodies strength and protection in Slavic mythology. Made with sterling silver 925, it's a powerful talisman for those seeking courage and resilience. An excellent gift for those embracing their Slavic roots.",
        "Святовита": "This pendant honors Svyatovit, the powerful Slavic sun deity. Crafted in sterling silver 925, it symbolizes light, wisdom, and cosmic balance. A meaningful gift for those celebrating Slavic spiritual heritage.",
    }
    
    # Find matching description
    for key, desc in descriptions.items():
        if key in ukrainian_name:
            return desc
    
    # Default description
    return f"This exquisite pendant features authentic Slavic and Nordic symbolism. Handcrafted in sterling silver 925, it carries deep cultural and spiritual meaning. A unique gift for those appreciating heritage craftsmanship and ancient traditions."

# Enrich each product
for product in products:
    # Extract clean Ukrainian name
    uk_name = extract_ukrainian_name(product['name'])
    
    # Generate English title
    product['title_en'] = translate_name(uk_name)
    
    # Generate description
    product['description_en'] = generate_description(uk_name, product['id'])
    
    # Convert price
    product['price_usd'] = parse_price(product['price'])

# Write back to file
with open('/Users/bitown/projects/fidelity/first-flight/pipeline/stage2_products.json', 'w', encoding='utf-8') as f:
    json.dump(products, f, ensure_ascii=False, indent=2)

print(f"Enriched {len(products)} products")
print("\nSample enriched product:")
if products:
    sample = products[0]
    print(f"ID: {sample['id']}")
    print(f"Ukrainian name: {extract_ukrainian_name(sample['name'])}")
    print(f"Title (EN): {sample['title_en']}")
    print(f"Description: {sample['description_en']}")
    print(f"Price: {sample['price']} → ${sample['price_usd']}")

