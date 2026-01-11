"""
LBL_ORNL lbnl50-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_ornl1064-ps-lat.es.net
LBL_ANL lbnl50-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_anl541b-ps-lat.es.net
LBL_FNAL lbnl50-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_fnalfcc-ps-lat.es.net
LBL_BNL lbnl50-ps-lat.es.net_bnl515-ps-lat.es.net
ORNL_LBL ornl1064-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_lbnl50-ps-lat.es.net
ORNL_ANL ornl1064-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_anl541b-ps-lat.es.net
ORNL_FNAL ornl1064-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_fnalfcc-ps-lat.es.net
ORNL_BNL ornl1064-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_bnl515-ps-lat.es.net
ANL_LBNL anl541b-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_lbnl50-ps-lat.es.net
ANL_ORNL anl541b-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_ornl1064-ps-lat.es.net
ANL_FNAL anl541b-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_fnalfcc-ps-lat.es.net
ANL_BNL anl541b-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_bnl515-ps-lat.es.net
FNAL_LBNL fnalfcc-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_lbnl50-ps-lat.es.net
FNAL_ORNL fnalfcc-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_fnalfcc-ps-lat.es.net
FNAL_ANL fnalfcc-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_anl541b-ps-lat.es.net
FNAL_BNL fnalfcc-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_bnl515-ps-lat.es.net
BNL_LBN bnl515-ps-lat.es.net_lbnl50-ps-lat.es.net
BLN_ORNL bnl515-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_ornl1064-ps-lat.es.net
BNL_ANL bnl515-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_anl541b-ps-lat.es.net
BNL_FNAL bnl515-ps-lat.es.net_eqxch2-ps-lat.es.net eqxch2-ps-lat.es.net_bnl515-ps-lat.es.net
"""

# 0                              latency_mean real,
# 1                              latency_sd real,
# 2                              packet_lost count,
# 3                              packet_reorder count,
# 4                              packet_dupe count
n = 4




print("LBL_ORNL,LBL_ANL,LBL_FNAL,LBL_BNL,ORNL_LBL,ORNL_ANL,ORNL_FNAL,ORNL_BNL,ANL_LBNL,ANL_ORNL,ANL_FNAL,ANL_BNL,FNAL_LBNL,FNAL_ORNL,FNAL_ANL,FNAL_BNL,BNL_LBN,BLN_ORNL,BNL_ANL,BNL_FNAL")

le = open("lbnl50-ps-lat.es.net_eqxch2-ps-lat.es.net","r").readlines()
led = dict()
for l in le:
    ls = l.split(",")
    led[ ls[2].strip() ] = [float(ls[3]), float(ls[4]), int(ls[5]), int(ls[6]), int(ls[7])]

el = open("eqxch2-ps-lat.es.net_lbnl50-ps-lat.es.net","r").readlines()
eld = dict()
for l in el:
    ls = l.split(",")
    eld[ ls[2].strip() ] = [float(ls[3]), float(ls[4]), int(ls[5]), int(ls[6]), int(ls[7])]

eo = open("eqxch2-ps-lat.es.net_ornl1064-ps-lat.es.net","r").readlines()
eod = dict()
for l in eo:
    ls = l.split(",")
    eod[ ls[2].strip() ] = [float(ls[3]), float(ls[4]), int(ls[5]), int(ls[6]), int(ls[7])]

ea = open("eqxch2-ps-lat.es.net_anl541b-ps-lat.es.net","r").readlines()
ead = dict()
for l in ea:
    ls = l.split(",")
    ead[ ls[2].strip() ] = [float(ls[3]), float(ls[4]), int(ls[5]), int(ls[6]), int(ls[7])]

eb = open("eqxch2-ps-lat.es.net_bnl515-ps-lat.es.net","r").readlines()
ebd = dict()
for l in eb:
    ls = l.split(",")
    ebd[ ls[2].strip() ] = [float(ls[3]), float(ls[4]), int(ls[5]), int(ls[6]), int(ls[7])]

ef = open("eqxch2-ps-lat.es.net_fnalfcc-ps-lat.es.net","r").readlines()
efd = dict()
for l in ef:
    ls = l.split(",")
    efd[ ls[2].strip() ] = [float(ls[3]), float(ls[4]), int(ls[5]), int(ls[6]), int(ls[7])]

lb = open("lbnl50-ps-lat.es.net_bnl515-ps-lat.es.net","r").readlines()
lbd = dict()
for l in lb:
    ls = l.split(",")
    lbd[ ls[2].strip() ] = [float(ls[3]), float(ls[4]), int(ls[5]), int(ls[6]), int(ls[7])]

oe = open("ornl1064-ps-lat.es.net_eqxch2-ps-lat.es.net","r").readlines()
oed = dict()
for l in oe:
    ls = l.split(",")
    oed[ ls[2].strip() ] = [float(ls[3]), float(ls[4]), int(ls[5]), int(ls[6]), int(ls[7])]

ae = open("anl541b-ps-lat.es.net_eqxch2-ps-lat.es.net","r").readlines()
aed = dict()
for l in ae:
    ls = l.split(",")
    aed[ ls[2].strip() ] = [float(ls[3]), float(ls[4]), int(ls[5]), int(ls[6]), int(ls[7])]

fe = open("fnalfcc-ps-lat.es.net_eqxch2-ps-lat.es.net","r").readlines()
fed = dict()
for l in fe:
    ls = l.split(",")
    fed[ ls[2].strip() ] = [float(ls[3]), float(ls[4]), int(ls[5]), int(ls[6]), int(ls[7])]

bl = open("bnl515-ps-lat.es.net_lbnl50-ps-lat.es.net","r").readlines()
bld = dict()
for l in bl:
    ls = l.split(",")
    bld[ ls[2].strip() ] = [float(ls[3]), float(ls[4]), int(ls[5]), int(ls[6]), int(ls[7])]

be = open("bnl515-ps-lat.es.net_eqxch2-ps-lat.es.net","r").readlines()
bed = dict()
for l in be:
    ls = l.split(",")
    bed[ ls[2].strip() ] = [float(ls[3]), float(ls[4]), int(ls[5]), int(ls[6]), int(ls[7])]

dt = open("DATETIME","r")

for t in dt.readlines():
    t2 = t.strip()

    data = t2

    # LBL-ORNL
    if ( (t2 in led) and (t2 in eod)):
        latency = led[t2][n] + eod[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # LBL-ANL
    if ( (t2 in led) and (t2 in ead)):
        latency = led[t2][n] + ead[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # LBL-FNAL
    if ( (t2 in led) and (t2 in efd)):
        latency = led[t2][n] + efd[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    if ( (t2 in lbd) ):
    # LBL-BNL
        latency = lbd[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # ORNL-LBL
    if ( (t2 in oed) and (t2 in eld)):
        latency = oed[t2][n] + eld[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # ORNL-ANL
    if ( (t2 in oed) and (t2 in ead)):
        latency = oed[t2][n] + ead[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # ORNL-FNAL
    if ( (t2 in oed) and (t2 in efd)):
        latency = oed[t2][n] + efd[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # ORNL-BNL
    if ( (t2 in oed) and (t2 in ebd)):
        latency = oed[t2][n] + ebd[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # ANL-LBL
    if ( (t2 in aed) and (t2 in eld)):
        latency = aed[t2][n] + eld[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # ANL-ORNL
    if ( (t2 in aed) and (t2 in eod)):
        latency = aed[t2][n] + eod[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # ANL-FNL
    if ( (t2 in aed) and (t2 in efd)):
        latency = aed[t2][n] + efd[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # ANL-BNL
    if ( (t2 in aed) and (t2 in ebd)):
        latency = aed[t2][n] + ebd[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # FNL-LBL
    if ( (t2 in fed) and (t2 in eld)):
        latency = fed[t2][n] + eld[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # FNL-ORNL
    if ( (t2 in fed) and (t2 in eod)):
        latency = fed[t2][n] + eod[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # FNL-ANL
    if ( (t2 in fed) and (t2 in ead)):
        latency = fed[t2][n] + ead[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # FNL-BNL
    if ( (t2 in fed) and (t2 in ebd)):
        latency = fed[t2][n] + ebd[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # BNL-LBL
    if ( (t2 in bld)):
        latency = bld[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # BNL-ORNL
    if ( (t2 in bed) and (t2 in eod)):
        latency = bed[t2][n] + eod[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # BNL-ANL
    if ( (t2 in bed) and (t2 in ead)):
        latency = bed[t2][n] + ead[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)

    # BNL-FNL
    if ( (t2 in bed) and (t2 in efd)):
        latency = bed[t2][n] + efd[t2][n]
    else:
        latency = "NA"

    data = data + "," + str(latency)


    print(data)
