#rail_enum.py

'''
Class-based "rail_enumns" - plain classes used as namespaces of string constants . This matches the 
reference design(no rail_enum module import needed) and is intentionally simple:
TrainStatus, TrainType , CoachClass , Zone .
'''

class TrainStatus:
    NOT_STARTED = "Not Yet Started"
    ON_TIME = "Running on time"
    LATE = "Running Late"
    EARLY = "Running Early"
    AT_STATION = "Halted at station"
    DEPARTED = "Departed"
    ARRIVED = "Arrived at Destination"
    CANCELLED = "Cancelled"

    ALL = (NOT_STARTED,ON_TIME,LATE,EARLY,AT_STATION,DEPARTED,ARRIVED,CANCELLED)

class TrainType:
    RAJDHANI = "Rajdhani Express"
    SHATABDI = "Shatabdi Express"
    DURONTO = "Duronto Express"
    SUPERFAST = "Superfast Express"
    EXPRESS = "Mail/ Express"
    PASSENGER = "Passenger"
    JAN_SHATA = "Jan Shatabdi"
    GARIB_RATH = "Garib Rath"

class CoachClass:
    SL = "Sleeper(SL)"
    AC3 = "3rd AC (3A)"
    AC2 = "2nd AC (2A)"
    AC1 = "1st AC (1A)"
    CC = "Chair Car(CC)"
    EC = "Executive Chair(EC)"
    GEN = "Genereal(GN)"

class Zone:
    NR = "Northern Railway"
    SR = "Southern Railway"
    ER = "Easter Railway"
    WR = "Wester Railway"
    CR = "Central Railway"
    SCR = "South Central Railway"
    NER = "North Central Railway"
    ECR = "East Central Railway"