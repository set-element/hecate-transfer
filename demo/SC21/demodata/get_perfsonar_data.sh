# get packet loss data
FILE_PLR1=`esmond-ps-get-bulk --url http://nettest.lbl.gov/ --src chic-owamp.es.net  --dest nettest.lbl.gov  --event-type packet-loss-rate  --output-format csv --start-time="2021-11-01" | grep writing | awk ' { print $3 } '`
FILE_PLR2=`esmond-ps-get-bulk --url http://nettest.lbl.gov/ --dest chic-owamp.es.net  --src nettest.lbl.gov  --event-type packet-loss-rate  --output-format csv --start-time="2021-11-01" | grep writing | awk ' { print $3 } '`

# get latency historgam data
FILE_OWD1=`esmond-ps-get-bulk --url http://nettest.lbl.gov/ --src chic-owamp.es.net  --dest nettest.lbl.gov  --event-type histogram-owdelay  --output-format csv --start-time="2021-11-01" | grep writing | awk ' { print $3 } '`
FILE_OWD2=`esmond-ps-get-bulk --url http://nettest.lbl.gov/ --dest chic-owamp.es.net  --src nettest.lbl.gov  --event-type histogram-owdelay  --output-format csv --start-time="2021-11-01" | grep writing | awk ' { print $3 } '`

# Take raw latency historgam CSV and extract the data e wat appropriately formatted
FILE_OWD1_=`echo $FILE_OWD1 | sed s/csv/data/g`
FILE_OWD2_=`echo $FILE_OWD2 | sed s/csv/data/g`
cat $FILE_OWD1 | awk -F\" ' { print $2 }  ' | sed s/u\'/\"/g | sed s/\'/\"/g | grep "{" > $FILE_OWD1_
cat $FILE_OWD2 | awk -F\" ' { print $2 }  ' | sed s/u\'/\"/g | sed s/\'/\"/g | grep "{" > $FILE_OWD2_

echo "$FILE_PLR1_ $FILE_PLR2_ $FILE_OWD1 $FILE_OWD2"

