from datetime import datetime

from curl_cffi import requests

PLATFORM_NAME = 'DC竞赛'


def parse_competition(competition):
    if competition.get('rewardType') != '奖金':
        return None
    # 必须字段
    name = competition['cmptName']
    id = competition['id']
    url = 'https://challenge.datacastle.cn/v3/cmptDetail.html?id={}'.format(id)

    reward = competition['reward']

    return name, url, reward


def get_data():
    url = 'https://challenge.datacastle.cn/v3/api/common/cmpt/getCmptListES.json?keword=&orderType=&type=&state=&page=1&pageSize=10'

    response = requests.get(url=url, impersonate="chrome", timeout=30)
    content = response.json()
    competitions = content['data']['map']['list']

    data = {'name': PLATFORM_NAME}
    cps = []
    for competition in competitions:
        description = competition['introduction']
        FORMAT = "%Y-%m-%dT%H:%M:%S.%fZ"
        deadline = datetime.strptime(competition['endTime'], FORMAT)
        start_time = datetime.strptime(competition['startTime'], FORMAT)
        
        items = competition['ztsList'] or [competition]
        for c in items:
            parsed = parse_competition(c)
            if parsed is None:
                continue
            name, url, reward = parsed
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
