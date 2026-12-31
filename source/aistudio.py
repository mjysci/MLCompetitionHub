from datetime import datetime, timedelta

from curl_cffi import requests

PLATFORM_NAME = 'AI Studio'


def parse_time(value):
    if not value:
        return None
    for time_format in ('%Y-%m-%d %H:%M:%S', '%Y/%m/%d'):
        try:
            return datetime.strptime(value, time_format) + timedelta(hours=8)
        except ValueError:
            continue
    raise ValueError('unrecognized time format: {}'.format(value))


def get_data():
    url = 'https://aistudio.baidu.com/studio/match/search?p=1&pageSize=10&matchType=1&matchStatus=1&orderBy=0'

    response = requests.get(url=url, impersonate="chrome", timeout=30)
    content = response.json()
    competitions = content['result']['data']

    data = {'name': PLATFORM_NAME}
    cps = []
    for competition in competitions:
        if int(competition.get('processCode', 0)) == 4:
            continue
        # 必须字段
        name = competition['matchName']
        url = 'https://aistudio.baidu.com/aistudio/competition/detail/' + str(
            competition['id'])
        description = competition['matchAbs']

        deadline = parse_time(competition.get('endTime'))
        start_time = parse_time(competition.get('startTime'))
        reward = competition.get('reward', '')

        cp = {
            'name': name,
            'url': url,
            'description': description,
            'deadline': deadline,
            'reward': reward,
            'start_time': start_time,
        }

        cps.append(cp)
    data['competitions'] = cps

    return data
