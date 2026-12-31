from datetime import datetime, timedelta

from curl_cffi import requests

PLATFORM_NAME = 'heywhale和鲸（Kesci）'
TIME_FORMAT = '%Y-%m-%dT%H:%M:%S.%fZ'


def parse_time(value):
    if value is None:
        return None
    return datetime.strptime(value, TIME_FORMAT) + timedelta(hours=8)


def build_competition(competition, name, description=None):
    return {
        'name': name,
        'url': 'https://www.kesci.com/home/competition/' + competition['_id'],
        'description': description or name,
        'deadline': parse_time(competition.get('EndDate')),
        'reward': competition.get('DisplayLabel') or competition.get('Award', ''),
        'start_time': parse_time(competition.get('StartDate')),
    }


def get_data():
    url = 'https://www.heywhale.com/v2/api/competitionsCommunity?perPage=12&page=1&excludeDetailType=WORKSHOP,TRAINING_CAMP,EXERCISE_DATA_ANALYSIS,EXERCISE_ALGORITHM,OTHER&Status=1'

    response = requests.get(url=url, impersonate="chrome", timeout=30)
    content = response.json()
    competitions = content['data']

    data = {'name': PLATFORM_NAME}
    cps = []
    for competition in competitions:
        if competition.get('IsSeriesCompetition'):
            parent_name = competition['Name']
            children = competition.get('childrenCompetitions') or []
            algorithm_children = [
                c for c in children if c.get('DetailType') == 'ALGORITHM'
            ]
            if algorithm_children:
                for child in algorithm_children:
                    name = parent_name + '——' + child['Name']
                    cps.append(build_competition(child, name))
            else:
                # The list API no longer fills in childrenCompetitions for
                # active series, so keep the series competition itself.
                cps.append(build_competition(competition, parent_name))
            continue

        if competition.get('DetailType') != 'ALGORITHM':
            continue

        cps.append(build_competition(competition, competition['Name']))

    data['competitions'] = cps

    return data
