#!/usr/bin/env python3
'''Печатает секцию markdown-файла по номеру заголовка (например, 5.3.5 или 9.21).

Использование:
    python section.py FILE NUM [CAP]
'''
import re
import sys


def section(text, num):
    # Заголовок секции начинается с её номера: '## 5.3.5 ' или '### 9.21 '.
    match = re.search(rf'^#{{1,4}} {re.escape(num)}[ .#]', text, flags=re.M)
    if not match:
        raise SystemExit(f'секция {num} не найдена')
    start = match.start()
    level = len(re.match(r'#+', text[start]).group(0))
    # Секция заканчивается на следующем заголовке того же или более высокого уровня.
    nxt = re.search(rf'^#{{1,{level}}} ', text[match.end():], flags=re.M)
    end = match.end() + nxt.start() if nxt else len(text)
    return text[start:end].strip()


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    path, num = sys.argv[1], sys.argv[2]
    cap = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    body = section(open(path, encoding='utf-8').read(), num)
    if 0 < cap < len(body):
        print(body[:cap])
        print(f'[... обрезано, всего {len(body)} симв.]')
    else:
        print(body)


if __name__ == '__main__':
    main()
