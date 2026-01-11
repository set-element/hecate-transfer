#!/usr/bin/env bash

start_date= $(date '+%Y-%m-%d %H:%M' -d '+1 minutes' -u)
end_date=$(date '+%Y-%m-%d %H:%M' -d '4 days' -u)

#blazar lease-create --reservation resource_type=network,network_name=mariam-network,resource_properties='["==","$segment_id","3502"]' --start-date "$start_date" --end-date "$end_date" mariam-network
#blazar lease-create --reservation resource_type=network,network_name=mariam-network,resource_properties='["==","$segment_id","3297"]' --start-date "$start_date" --end-date "$end_date" mariam-network

/Users/mkiran/Library/Python/3.7/bin/blazar lease-create --reservation resource_type=network,network_name=mariam-network,resource_properties='["==","$physical_network","exogeni"]' --start-date "$start_date" --end-date "$end_date" mariam-network
