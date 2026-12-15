"""Assemble the evidence and judgments for reuse, keyed by stable identifiers."""
from observe import HERE,read,write
import csv
inv=read(HERE/'inventory.json')
def rows(name):
    with name.open() as fp:
        return list(csv.DictReader(fp))
leads=[]
for sub in ('.','pilot','fourth'):
    d=HERE/sub
    lead=read(d/'selection.json')
    a=read(d/'ata-summary.json') if (d/'ata-summary.json').exists() else None
    tests=read(d/'instrument.json')
    leads.append(dict(candidate_id=lead['candidate_id'],analysis_directory=sub,measurement=lead,
        instrument=tests,ata_measured_pairs=a['0']['scans'] if a else 0,
        ata_rank_of_81=a['0']['rank_of_81'] if a else None,
        ata_reverse_rank_of_81=a['1']['rank_of_81'] if a else None,
        status='unconfirmed',next_test='new_epoch_simultaneous_target_control_local_RFI_logs',
        priority='low' if not lead['fixed_ON_above'] and not lead['drift_ON_above'] else 'review'))
write(HERE/'interpretation.json',dict(schema_version=1,date=inv['date'],target=inv['target'],
    input_revision=inv['input_revision'],observation_date=inv['observation_date'],
    confirmed_extraterrestrial=False,modulation_established=False,
    conclusion='No independent confirmation. A non-detection does not constrain unobserved windows.',
    telescope='GBT',stream='blc26',coverage_file='inventory.json',new_windows=inv['total_windows']-inv['previous_windows'],
    leads=leads,previous_pair=dict(ids=['GBT-61027-blc26-'+s+'-C26-b20-f48128' for s in ['0047','0049']],
    analysis=read(HERE/'contrast.json'),status='unconfirmed',priority='independent_epoch_only',
    note='Same 41 ATA scans reanalysed. No independent new epoch at this frequency.'),
    pulse_holdout=read(HERE/'pulses.json'),sensitivity=read(HERE/'paired.json'),
    next_search=inv['next_search'],limitations=['uncalibrated search score','incomplete frequency coverage','RFI logs unavailable','no phase information'],
    primary_study='https://seti.berkeley.edu/atlas/Breakthrough_Listen_Observations_of_3I_Atlas_with_the_GBT.pdf'))
