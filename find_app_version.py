#!/usr/bin/env python3
import requests
import bs4
import argparse
import re


def get_apps():
    apps = {}
    with open('Dockerfile', 'r') as f:
        for line in f.read().splitlines():
            if line.startswith('ARG') and "_version" in line:
                name, _, current = line.split(' ')[1].partition('=')
                apps[name.split('_version')[0]] = current
    return apps


def version_key(v):
    return [int(x) if x.isdigit() else 0 for x in re.split(r'[.\-+]', v)]


def write_versions(found):
    with open('Dockerfile', 'r') as f:
        content = f.read()
    for app, new in found.items():
        pattern = re.compile(rf'^(ARG {re.escape(app)}_version=)(\S+)$', re.M)
        m = pattern.search(content)
        if not m or m.group(2) == new:
            continue
        old = m.group(2)
        if version_key(new) < version_key(old):
            print(f'WARNING: not downgrading {app}: {old} -> {new}')
            continue
        print(f'Updated {app}: {old} -> {new}')
        content = pattern.sub(lambda m: m.group(1) + new, content, count=1)
    with open('Dockerfile', 'w') as f:
        f.write(content)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--version', '-v', required=True)
    parser.add_argument('--write', '-w', action='store_true',
                        help='update the ARG lines in Dockerfile')
    parser.add_argument('--changed-only', '-c', action='store_true',
                        help='only print versions that differ from Dockerfile')
    args = parser.parse_args()
    found = {}
    version = args.version
    for app, current in get_apps().items():
        url = f'https://apps.nextcloud.com/apps/{app}'
        try:
            res = requests.get(url)
            soup = bs4.BeautifulSoup(res.text, 'html.parser')
            try:
                table = soup.find_all('table')[0]
                rows = table.find_all('tr')
                for row in rows:
                    cols = row.find_all('td')
                    if len(cols) == 0:
                        continue
                    if cols[0].text == version:
                        found[app] = cols[1].text
                        new = cols[1].text
                        if args.write:
                            pass
                        elif not args.changed_only:
                            print(f'ARG {app}_version={new}')
                        elif new != current:
                            if version_key(new) < version_key(current):
                                print(f'WARNING: downgrade {app}: {current} -> {new}')
                            else:
                                print(f'ARG {app}_version={new}')
                        break
            except IndexError:
                continue
        except requests.exceptions.HTTPError:
            continue
    if args.write:
        write_versions(found)


if __name__ == '__main__':
    main()
