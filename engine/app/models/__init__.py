# Svaki model mora da se uveze ovde, inace ga migracija ne vidi.
from .users import Gender, Role, RoleRequest, RoleRequestStatus, User
from .massif import Massif
from .trail import Trail, TrailStep
from .interactions import Comment, Favorite, Follow, Rating
from .hike_log import HikeLog
from .notification import Notification
