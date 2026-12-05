import argparse,json
from backend.core.evidence_tools import search_evidence

def main():
    p=argparse.ArgumentParser(description='Local Saarthi evidence CLI')
    p.add_argument('question'); args=p.parse_args()
    print(json.dumps(search_evidence(args.question),ensure_ascii=True))
if __name__=='__main__': main()
