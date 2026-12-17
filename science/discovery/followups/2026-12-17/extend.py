"""Download the fifth blc26 strip with resumable block files."""
import sys
from concurrent.futures import ProcessPoolExecutor
from observe import HERE, read, download
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        for scan,data in pool.map(download,read(HERE/'sources.json')):
            print(scan,len(data['windows']))
