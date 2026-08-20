from kaggle_environments import make
env = make('kaggriculture', debug=False)
env.run(['starter', './agent.py'])
for step in env.steps:
    if step[1].action:
        mkt = step[1].action.get('market', [])
        non_hire = [m for m in mkt if m[0] != 'HIRE']
        hires = sum(1 for m in mkt if m[0] == 'HIRE')
        if non_hire or hires > 0:
            print(f"Day {step[0].observation['day']} Agent Market: Hires={hires}, Actions={non_hire}")
    if step[0].observation['hour'] == 23:
        print(f"Day {step[0].observation['day']} Agent Money: {step[0].observation['farms'][1]['money']}")
rewards = [env.steps[-1][0].reward, env.steps[-1][1].reward]
print(f'Final money: Starter={rewards[0]}, Agent={rewards[1]}')
