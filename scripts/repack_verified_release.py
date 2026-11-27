#!/usr/bin/env python3
"""维护发行封装；保留原生检查证据并断言每个目标的核心二进制逐字节不变。"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import zipfile
import core_release as release


def repack(directory, version, output, verification_url):
    directory,output=Path(directory),Path(output)
    old=json.loads((directory/'input-lock.json').read_text(encoding='utf-8'))
    release.activate_lock(old)
    summary=release.verify_release(directory)
    commit=release.run(['git','rev-parse','HEAD'],release.ROOT)
    new=deepcopy(old)
    recipe=release.make_lock(old['source']['tag'],old['source']['sha'],version,commit,old['supply_policy'])
    new.update(cart_version=version,release_tag=release.CORE+'/v'+version,recipe=recipe['recipe'])
    release.require_recipe_checkout(new)
    output.mkdir(parents=True,exist_ok=True)
    if summary['source_archive']:
        shutil.copy2(directory/summary['source_archive']['file'],output/summary['source_archive']['file'])
    for report in summary['artifacts']:
        prefix='cores/'+release.CORE+'/'
        target=report['target'];entry='targets/'+target+'/'+release.CORE+'.'+release.extension(target)
        with zipfile.ZipFile(directory/report['file']) as archive:
            binary=archive.read(prefix+entry)
            license_bytes=archive.read('LICENSE')
            settings=json.loads(archive.read(report['evidence']['settings']['path'])) if report['evidence'].get('settings') else None
            runtime={path:archive.read(path) for path in report['evidence'].get('runtime_files',{})}
        if hashlib.sha256(binary).hexdigest()!=report['binary_sha256']:raise ValueError('原生二进制已变化')
        inputs=output/'repack-inputs'/target;inputs.mkdir(parents=True)
        binary_path=inputs/('core.'+release.extension(target));binary_path.write_bytes(binary)
        license_path=inputs/'LICENSE';license_path.write_bytes(license_bytes)
        evidence=deepcopy(report['evidence'])
        evidence['native_verification_origin']={'url':verification_url,'recipe_commit':old['recipe']['commit'],'cart_sha256':report['sha256'],'binary_sha256_unchanged':report['binary_sha256']}
        generated=release.package(new,target,binary_path,license_path,evidence,output,runtime,settings=settings)
        if generated['binary_sha256']!=report['binary_sha256']:raise ValueError('维护封装改变了二进制')
    # 输入暂存放在子目录；发布只接受外层已登记制品。
    return release.verify_release(output)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--version',required=True)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--verification-url',required=True)
    args=parser.parse_args()
    result=repack(args.directory,args.version,args.output,args.verification_url)
    print(json.dumps({'core':release.CORE,'version':args.version,'targets':[x['target'] for x in result['artifacts']],'binary_unchanged':True}))
