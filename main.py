import time
import re
from collections import Counter
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def detect_category(name):

    if not name:
        return "Другое"
    
    name_lower = name.lower()
    
    categories = {
        'Парфюмерия': ['парфюмерная вода', 'туалетная вода', 'духи', 'парфюм', 'perfume', 'toilette', 'edp', 'edt'],
        'Волосы': ['шампунь', 'кондиционер', 'маска для волос', 'сыворотка для волос', 'лак для волос', 'спрей для волос', 'масло для волос', 'бальзам для волос'],
        'Лицо': ['крем для лица', 'сыворотка для лица', 'маска для лица', 'очищение', 'тонизирующий', 'увлажняющий', 'пилинг', 'скраб'],
        'Макияж': ['тушь', 'помада', 'тональный', 'консилер', 'румяна', 'тени', 'карандаш', 'подводка', 'база под макияж', 'хайлайтер'],
        'Тело': ['крем для тела', 'лосьон для тела', 'масло для тела', 'скраб для тела', 'гель для душа', 'молочко для тела'],
        'Уход': ['сыворотка', 'средство', 'эмульсия', 'тонизирующий', 'актив'],
    }
    
    for category, keywords in categories.items():
        for keyword in keywords:
            if keyword in name_lower:
                return category
    
    return "Другое"


def extract_volume(name):

    if not name:
        return ""
    
    volume_match = re.search(r'(\d+)\s*мл', name.lower())
    if volume_match:
        return f"{volume_match.group(1)} мл"
    
    return ""


def read_articles_from_file():

    articles = []
    
    try:
        with open('product.txt', 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
            first_line = lines[0].strip().lower()
            if 'артикул' in first_line or 'article' in first_line:
                start_line = 1
            else:
                start_line = 0
            
            for line in lines[start_line:]:
                line = line.strip()
                if not line:
                    continue
                    
                parts = line.split('\t')
                if parts:
                    article = parts[0].strip()
                    if article and len(article) >= 5: 
                        articles.append({
                            'article': article,
                            'original_name': parts[1] if len(parts) > 1 else '',
                            'brand': parts[2] if len(parts) > 2 else ''
                        })
    
    except FileNotFoundError:
        print(f"\n❌ ОШИБКА: Файл 'product.txt' не найден!")
        print("📁 Убедитесь, что файл находится в той же папке")
        return []
    except Exception as e:
        print(f"\n❌ ОШИБКА при чтении файла: {e}")
        return []
    
    return articles


def get_all_products():

    articles = read_articles_from_file()
    
    if not articles:
        print("\n❌ Нет артикулов для обработки!")
        print("📁 Проверьте содержимое файла product.txt")
        print("   Формат должен быть: артикул<TAB>название<TAB>бренд")
        return []
    
    print(f"\n📦 Всего артикулов: {len(articles)}")
    print("🚀 Запуск браузера...\n")
    
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')
    options.add_argument('--lang=ru')
    options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
    
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    
    results = []
    start_time = time.time()
    
    for i, item in enumerate(articles, 1):
        article = item['article']
        print(f"🔍 [{i}/{len(articles)}] Ищу {article}...", end=" ")
        
        try:
            url = f"https://www.letu.ru/search?Dy=1&Ntt={article}&SmartSearch=false"
            driver.get(url)
            
            wait = WebDriverWait(driver, 5)
            
            price_element = wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'span.re-product-tile-price__text--actual'))
            )
            price = price_element.get_attribute('innerText').strip()
            price = ' '.join(price.split())
            
            try:
                brand_element = driver.find_element(By.CSS_SELECTOR, 'span[data-at-product-tile-brand]')
                brand = brand_element.text.strip()
            except:
                brand = item.get('brand', '')
            
            try:
                name_element = driver.find_element(By.CSS_SELECTOR, 'span[data-at-product-tile-title]')
                product_name = name_element.text.strip()
            except:
                product_name = item.get('original_name', '')
            
            full_name = f"{brand} {product_name}".strip()
            if not full_name:
                full_name = item.get('original_name', '')
            
            category = detect_category(full_name)
            volume = extract_volume(full_name)
            
            print(f"✅ {price}")
            results.append({
                'article': article,
                'name': full_name,
                'brand': brand,
                'price': price,
                'category': category,
                'volume': volume,
                'status': 'Найдена'
            })
            
        except Exception as e:
            print(f"❌ Ошибка: {str(e)[:40]}")
            results.append({
                'article': article,
                'name': item.get('original_name', ''),
                'brand': item.get('brand', ''),
                'price': '-',
                'category': 'Не определена',
                'volume': '',
                'status': 'Не найдена'
            })
    
    driver.quit()
    elapsed = time.time() - start_time
    
    save_results(results, elapsed, len(articles))
    
    return results


def save_results(results, elapsed_time, total_count):
    
    # 1. prices_detailed.txt - полный отчет
    with open('prices_detailed.txt', 'w', encoding='utf-8') as f:
        f.write("Артикул\tНазвание\tБренд\tЦена\tКатегория\tОбъем\tСтатус\n")
        for r in results:
            f.write(f"{r['article']}\t{r['name']}\t{r['brand']}\t{r['price']}\t{r['category']}\t{r['volume']}\t{r['status']}\n")
    
    # 2. prices_simple.txt - краткий отчет
    with open('prices_simple.txt', 'w', encoding='utf-8') as f:
        f.write("Артикул\tЦена\tНазвание\tКатегория\n")
        for r in results:
            f.write(f"{r['article']}\t{r['price']}\t{r['name'][:50]}\t{r['category']}\n")
    
    # 3. articles_only.txt - только артикулы с ценами
    with open('articles_only.txt', 'w', encoding='utf-8') as f:
        for r in results:
            if r['status'] == 'Найдена':
                f.write(f"{r['article']}\t{r['price']}\n")
    
    category_stats = Counter(r['category'] for r in results if r['status'] == 'Найдена')
    
    # Выводим статистику
    print("\n" + "=" * 70)
    print("📊 СТАТИСТИКА:")
    print("=" * 70)
    print(f"   Всего товаров: {total_count}")
    print(f"   Найдено цен: {sum(1 for r in results if r['status'] == 'Найдена')}")
    print(f"   Время: {elapsed_time:.2f} сек ({elapsed_time/total_count:.2f} сек/товар)")
    
    print("\n📊 КАТЕГОРИИ:")
    for category, count in category_stats.most_common():
        print(f"   {category}: {count} товаров")
    
    print("\n📁 СОЗДАННЫЕ ФАЙЛЫ:")
    print("   📄 prices_detailed.txt - полная информация")
    print("   📄 prices_simple.txt - краткая информация")
    print("   📄 articles_only.txt - только артикулы с ценами")


if __name__ == "__main__":
    print("=" * 70)
    print("🛍️  ПАРСЕР ЦЕН L'ETOILE")
    print("=" * 70)
    print("\n📁 Чтение файла: product.txt")
    
    results = get_all_products()
    
    if results:
        print("\n" + "=" * 70)
        print("✅ ГОТОВО!")
        print("=" * 70)
        print("\n📄 Результаты сохранены в файлы:")
        print("   • prices_detailed.txt")
        print("   • prices_simple.txt")
        print("   • articles_only.txt")
    else:
        print("\n❌ Не удалось получить результаты")
    
    print("\n" + "=" * 70)