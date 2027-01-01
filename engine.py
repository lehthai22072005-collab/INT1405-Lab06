"""Mô phỏng một proxy và năm replica có một phiếu mỗi node."""
from collections import deque
from threading import RLock
import json
import time

if __package__:
    from .core import LabError
else:
    from core import LabError

N = 5


def validate_quorum(nr, nw):
    if any(type(value) is not int or not 1 <= value <= N for value in (nr, nw)):
        raise LabError('NR và NW phải là số nguyên từ 1 đến 5.')
    return {
        'N': N, 'NR': nr, 'NW': nw,
        'read_write_overlap': nr + nw > N,
        'write_write_overlap': 2 * nw > N,
        'valid': nr + nw > N and 2 * nw > N,
    }


class Lab:
    config = dict(
        number=6, title='Quorum-Based Key-Value Store',
        subtitle='5 replica mô phỏng · Một phiếu mỗi replica · Quy tắc Gifford',
        scenarios=[['read_heavy', 'Đọc nhiều · NR=1, NW=5'],
                   ['balanced', 'Cân bằng · NR=3, NW=3'],
                   ['invalid', 'Cấu hình sai · NR=2, NW=2']],
        fields=[dict(name='nr', label='Read quorum NR', type='number', value=3, min=1, max=N),
                dict(name='nw', label='Write quorum NW', type='number', value=3, min=1, max=N),
                dict(name='key', label='Key', type='text', value='profile'),
                dict(name='value', label='Value', type='text', value='Alice'),
                dict(name='node', label='Replica', type='select', options=[f'S{i}' for i in range(1, N+1)])],
        actions=[['validate', 'Kiểm định NR/NW'], ['write', 'Ghi'], ['read', 'Đọc'],
                 ['toggle', 'Đổi Online/Offline'], ['reset', 'Reset']],
        note='Cần NR + NW > 5 và 2 × NW > 5. Mỗi phiên mô phỏng dùng một cấu hình cố định sau lần ghi đầu tiên.',
    )

    def __init__(self):
        self.lock = RLock()
        self.events = deque(maxlen=100)
        self.reset()

    def reset(self):
        self.stores = {f'S{i}': {} for i in range(1, N+1)}
        self.online = set(self.stores)
        self.version = 0
        self.policy = None
        self.events.clear()
        self.last = {}

    def close(self):
        pass

    def event(self, kind, message):
        self.events.append(dict(at=time.time(), actor='PROXY', kind=kind, message=message))
        print(f'[LAB06] {kind} {message}', flush=True)

    def snapshot(self):
        nodes = [dict(id=node, online=node in self.online, detail={'records': records})
                 for node, records in self.stores.items()]
        return dict(nodes=nodes, result=self.last, events=list(self.events), links=[])

    def access(self, operation, rule, key, value=None):
        if not rule['valid']:
            raise LabError('Cấu hình không hợp lệ. Hãy kiểm tra cả hai quy tắc chồng lấn.')
        policy = (rule['NR'], rule['NW'])
        if self.policy is not None and policy != self.policy:
            raise LabError('Hãy Reset dữ liệu trước khi thay đổi quorum của một phiên đang ghi.')
        required = rule['NW'] if operation == 'WRITE' else rule['NR']
        available = [node for node in self.stores if node in self.online]
        if len(available) < required:
            reason = f'{operation} bị từ chối · {len(available)}/{required} phiếu.'
            self.event('REJECT', reason)
            return dict(message=reason, accepted=False, online=len(available), required=required)
        voters = available[:required]
        if operation == 'WRITE':
            self.policy = policy
            self.version += 1
            record = dict(value=value, version_number=self.version)
            for node in voters:
                self.stores[node][key] = record
        else:
            records = [self.stores[node][key] for node in voters if key in self.stores[node]]
            record = max(records, key=lambda row: row['version_number'], default=None)
        version = record['version_number'] if record else 0
        message = f'{operation} {key} · {len(voters)}/{required} phiếu · v{version}'
        self.event(operation, f'{message} · {", ".join(voters)}')
        return dict(message=message, accepted=True, required=required, votes=voters, record=record)

    def action(self, action, data):
        if action == 'reset':
            self.reset()
            return dict(message='Đã reset dữ liệu và đưa cả 5 replica lên lại.')
        if action == 'toggle':
            node = data.get('node')
            if node not in self.stores:
                raise LabError('Chọn replica hợp lệ.')
            self.online.symmetric_difference_update({node})
            message = f'{node} {"đã online" if node in self.online else "đã offline"}'
            self.event('STATUS', message)
            return dict(message=message)
        if action in {'read_heavy', 'balanced', 'invalid'}:
            self.reset()
            nr, nw = {'read_heavy': (1, 5), 'balanced': (3, 3), 'invalid': (2, 2)}[action]
            rule = validate_quorum(nr, nw)
            self.event('RULES', f'NR={nr}, NW={nw} · Hợp lệ: {rule["valid"]}')
            if not rule['valid']:
                try:
                    self.access('WRITE', rule, 'profile', 'Alice')
                except LabError as exc:
                    self.event('REJECT', str(exc))
                    return dict(message=str(exc), quorum=rule)
            key = 'profile'
            first = self.access('WRITE', rule, key, 'Alice')
            failures = {'S5'} if action == 'read_heavy' else {'S1', 'S2'}
            self.online.difference_update(failures)
            self.event('STATUS', f'Giả lập offline {", ".join(sorted(failures))}')
            second = self.access('WRITE', rule, key, 'Bob')
            read = self.access('READ', rule, key)
            return dict(message=f'NR={nr}, NW={nw} · Còn {len(self.online)}/5 replica',
                        quorum=rule, initial_write=first, write_after_failure=second, read_after_failure=read)
        rule = validate_quorum(data.get('nr'), data.get('nw'))
        if action == 'validate':
            self.event('RULES', f'NR={rule["NR"]}, NW={rule["NW"]} · Hợp lệ: {rule["valid"]}')
            return rule
        key, value = data.get('key', ''), data.get('value', '')
        if not isinstance(key, str) or not 1 <= len(key) <= 60:
            raise LabError('Key phải có 1–60 ký tự.')
        if not isinstance(value, str) or len(value) > 500:
            raise LabError('Value tối đa 500 ký tự.')
        if action in {'read', 'write'}:
            return self.access(action.upper(), rule, key, value)
        raise LabError('Thao tác không hợp lệ.')


if __name__ == '__main__':
    lab = Lab()
    for scenario in ('read_heavy', 'balanced', 'invalid'):
        print(json.dumps(lab.action(scenario, {}), ensure_ascii=False, indent=2))
