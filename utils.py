def find_intervals(arr):
    """
    Find intervals of continuous 1s in an array. 
    TODO: In the future, will be an optimization function.

    Args:
        arr (list): A list of integers (0s and 1s).
    
    Returns:
        list: A list of tuples representing start and end indices of intervals.
    """
    intervals = []
    start = None

    for i, value in enumerate(arr):
        if value == 1:
            if start is None:  # Start of a new interval
                start = i
        else:
            if start is not None:  # End of the current interval
                intervals.append((start, i - 1))
                start = None

    # Add the last interval if it ends at the last index
    if start is not None:
        intervals.append((start, len(arr) - 1))

    return intervals