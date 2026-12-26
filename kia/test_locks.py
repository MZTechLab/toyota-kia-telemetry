from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch
import app

def test(target, values, stamp, expected):
    v=SimpleNamespace(id='test',last_updated_at=datetime.fromtimestamp(stamp,timezone.utc))
    for side,val in zip(('front_left','front_right','back_left','back_right'),values):
        setattr(v,side+'_door_is_locked',val)
    with patch('app.time.sleep'),patch('app.capture'):
        result=app.confirm_locks(Mock(),v,target,datetime.fromtimestamp(5,timezone.utc),10)
        assert result.startswith('Potwierdzono')==expected,result

test(True,[True]*4,12,True)
test(False,[False]*4,12,True)
test(True,[True]*4,5,False)
test(False,[False]*4,8,False)
test(True,[True,True,True,None],12,False)
test(False,[False,False,True,False],12,False)
print("6 OK")
