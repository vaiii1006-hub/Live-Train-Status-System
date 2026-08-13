# exception.py 

'''
Custome exception hierarchy. Letting menu.py catch Raiway error once at the top of the loop (instead of Base Exception) means 
real bugs still surface with a tracebook in the Logs,while expected user-input problems (unknown train,bad station, invalid route  ) get a clean one-line
message

'''

class RailwayError(Exception):
    #Base class for all customer exceptions raised by this system 
    pass 

class TrainNotFoundError(RailwayError):
    #Raised when a train number / search fragment matches nothing
    pass 

class StationNotFoundError(RailwayError):
    #Raised when a station code is not present in the database matches nothing
    pass 

class InvalidRouteError(RailwayError):
    #Raised when a sub-journey isn't valid for a train's route
    pass 

class BookingError(RailwayError):
    #Raised when a PNR booking request can't be fulfilled
    pass 

class TrackerError(RailwayError):
    #Raised for LiveTracker setup/lifecycle problem 
   pass 


