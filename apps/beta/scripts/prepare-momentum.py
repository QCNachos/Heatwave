"""Read the two pinned research archives locally. Emit anonymous contiguous runs."""
import csv, gzip, hashlib, json, sys
from collections import Counter, defaultdict
from itertools import groupby

def check(path, digest):
    with open(path,'rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest() != digest:
            raise ValueError('Unexpected dataset version')

youtube,twitch=sys.argv[1:]
check(youtube,'5dfe0d03003761f31068848000de700f4265f8427fe96fe6115abe6f42150d84')
check(twitch,'11d3bdb49683f651eb6b0ba806bf317db68646efc0c7de2d02d750201fd8ef69')
with gzip.open(youtube) as f:
    data=json.load(f)
end=int(data['prev_scan_ts']//3600)
runs=defaultdict(list)
def split(source, hours):
    for present,group in groupby(hours,lambda x:x is not None):
        series=list(group)
        if present and len(series)>=5:
            runs[source].append(series)

# One fixed video basket per channel. Never substitute zeros for missing counters.
for channel in data['channels'].values():
    series=[]
    for history in channel['video_histories'].values():
        values={round(t/3600):v for t,v in history if abs(t-round(t/3600)*3600)<=180}
        if end-48 in values:
            series.append(values)
    if not series: continue
    def delta(t):
        if any(t not in v or t-1 not in v for v in series):
            return None
        net=sum(v[t]-v[t-1] for v in series)
        return net if net>=0 else None
    split('YouTube',map(delta,range(end-47,end+1)))

# Treat chat observation intervals as [start,stop). Exclude partial broadcast hours.
streams=defaultdict(list)
with open(twitch) as f:
    for _,stream,_,start,stop in csv.reader(f):
        streams[stream].append((int(start),int(stop)))
for rows in streams.values():
    first=min(a for a,b in rows)
    last=max(b for a,b in rows)
    if last-first<30: continue
    starts=Counter(a for a,b in rows)
    active=Counter()
    for a,b in rows:
        active.update(range(a,b))
    def arrivals(t):
        if min(active[i] for i in range(t,t+6))>0:
            return sum(starts[i] for i in range(t,t+6))
        return None
    split('Twitch',map(arrivals,range((first//6+1)*6,(last//6)*6,6)))

with open('../../clavicular_hourly_social_oracle_data_2025-04-01_to_2026-03-31.csv') as f:
    split('Synthetic', (int(row['youtube_views_1h']) for row in csv.DictReader(f)))
json.dump(runs,sys.stdout)
