"""Download precisely the six-way coverage, leaving partial blocks out."""
from observe import OUT,ROOT,read,download,survey
from concurrent.futures import ProcessPoolExecutor
survey.BLOCKS=tuple(read(OUT/'coverage.json')['blocks'])
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        manifest=dict(pool.map(download,read(OUT/'sources.json')))
    assert manifest==read(OUT/'samples.json')
