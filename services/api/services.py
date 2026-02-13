from datetime import date
from .client import APIClient
from .models import Group, ScheduleItem

class SCheduleService:
    def __init__(self, client: APIClient):
        self._client  = client

    async def get_groups(self) -> list[Group]:
        raw = await self._client.get('/group')
        data = raw['data']
        return [Group(id=item['id'], name=item['name']) for item in data]
