import sqlite3

from math import nan

from zoneinfo import ZoneInfo
from datetime import datetime, timezone

from random import random

from bokeh.layouts import column, row
from bokeh.models import Button, Toggle, ColumnDataSource, Range1d, DataRange1d, LinearAxis, Legend, RadioButtonGroup
from bokeh.palettes import Category20
from bokeh.plotting import figure, curdoc
from bokeh.server.callbacks import PeriodicCallback

def wirenum(s:str):
    head = s.rstrip('0123456789')
    tail = s[len(head):]
    return tail

dblabels = [
    "unixtime_ms",
    "measure7",
    "measure8",
    "measure9",
    "measure10",
    "measure11",
    "measure12",
    "measure13",
    "measure14",
    "measure15",
    "measure16",
    "measure17",
    "measure18",
    "measure19",
    "measure20",
    "measure21",
    "measure22",
    "measure23",
    "measure24",
    "flag7",
    "flag8",
    "flag9",
    "flag10",
    "flag11",
    "flag12",
    "flag13",
    "flag14",
    "flag15",
    "flag16",
    "flag17",
    "flag18",
    "flag19",
    "flag20",
    "flag21",
    "flag22",
    "flag23",
    "flag24"
]

plot_buff_depth = 2000

db = sqlite3.connect("/home/spacephysics/thermovac/data/tvac.db", check_same_thread=False)
cursor = db.cursor()

dbsource = ColumnDataSource({name: [] for name in dblabels} | {'time': []})

fig = figure(
    width=800,
    # x_range=(10, 30),
    x_axis_label="Temperature [ºC]",
    y_axis_label="Time [UTC]",
    y_axis_type="datetime",
    sizing_mode='stretch_height',
    x_range=DataRange1d(),
    y_range=DataRange1d(),
)

# plotting all sensors:

legendel = []
for k, col in zip(range(1,18,1), Category20[20]):
    p = fig.step(
        x=dblabels[k], y='time',
        source=dbsource,
        color=col
    )
    legendel.append(('wire '+wirenum(dblabels[k]), [p]))

legend = Legend(items=legendel)

fig.add_layout(legend, 'right')
legend.click_policy="hide"

i = 0
tzs = ['UTC', 'Local time']
tzk = 0
last_time = 0

# # create a callback that adds a number in a random location
def push_callback():
    global i
    global last_time
    # print(f"it feels like I've been clicked {i} times...")

    # print("querying...")
    data = cursor.execute("SELECT * FROM thermistors WHERE unixtime_ms > :last_time ORDER BY unixtime_ms ASC LIMIT 30", {"last_time": last_time}).fetchall()

    i = i + 1

    if len(data) == 0:
        # print("got nothin")
        return

    new_data = dict()
    for row in data:
        rv = []
        for k,v in enumerate(row):
            # rectify None to math.nan (Bokeh plots None as 0)
            if not v:
                v = nan

            # create key if it doesn't exist, or append to it if it does:
            new_data.setdefault(dblabels[k],[]).append(v)
            if dblabels[k] == 'unixtime_ms':
                if tzs[tzk] == 'UTC':
                    dt = datetime.fromtimestamp(v / 1000, tz=timezone.utc)
                elif tzs[tzk] == 'Local time':
                    dt = datetime.fromtimestamp(v / 1000)
                new_data.setdefault('time', []).append(dt)

    # update the latest time for next query
    last_time = max(new_data['unixtime_ms'])

    dbsource.stream(new_data, rollover=plot_buff_depth)

    # fig.extra_y_ranges = {"local": Range1d(
    #     start=min(new_data['time']).astimezone(ZoneInfo("localtime")), end=max(new_data['time']).astimezone(ZoneInfo("localtime"))
    # )}

def timezone_callback(value, old, new):
    global tzk
    tzk = new
    fig.yaxis.axis_label = f"Time [{tzs[tzk]}]"
    if tzs[tzk] == 'Local time':
        dbsource.data['time'] = [t.astimezone() for t in dbsource.data['time']]
    elif tzs[tzk] == 'UTC':
        dbsource.data['time'] = [t.astimezone(timezone.utc) for t in dbsource.data['time']]

    push_callback()

# add a button widget and configure with the call back
update_button = Button(label="Update")
update_button.on_event('button_click', push_callback)
timezone_radio = RadioButtonGroup(labels=tzs, active=0)
timezone_radio.on_change('active', timezone_callback)

plot_container = row(fig, sizing_mode="stretch_height")
buttons = row(update_button, timezone_radio)
# buttons = row(update_button)
layout = column(buttons, plot_container)
layout.sizing_mode = "stretch_both"

# populate the DOM
curdoc().add_root(layout)

# periodically call back for more data
curdoc().add_periodic_callback(push_callback, 10_000)
