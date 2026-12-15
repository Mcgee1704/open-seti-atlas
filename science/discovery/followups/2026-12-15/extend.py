"""Download the fourth strip, keeping atomic block files for partial coverage."""
import sys
from concurrent.futures import ProcessPoolExecutor
from observe import HERE, read, download
if __name__=='__main__':
    assert '--fourth' in sys.argv
    with ProcessPoolExecutor(6) as pool:
        for scan,data in pool.map(download,read(HERE/'sources.json')):
            print(scan,len(data['windows']))
