"""Retain pristine MW's exact native sky bank after scenery suppression."""
import hashlib,json,mmap,struct,sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "source-world"))

from source_ir import chunks

SKY_MODELS = {0x90F70174, 0xBE43EDBB, 0xED85BA82}

def sha(b):return hashlib.sha256(b).hexdigest()
def main(work,original_stream,output):
    work=Path(work);original_stream=Path(original_stream);output=Path(output)
    if output.exists():raise ValueError('Immutable native sky output exists')
    original=(work/'offline-original-references/mw-pristine/GLOBAL/InGameA.bun').read_bytes()
    offset,sky=find_sky_bank(original_stream)
    result=combine_sky(original,offset,sky)
    output.mkdir(parents=True);(output/'InGameA.bun').write_bytes(result);(output/'original-sky-bank.bun').write_bytes(sky)
    with original_stream.open("rb") as stream:
        stream_sha = hashlib.file_digest(stream, "sha256").hexdigest()
    report=dict(passed=True,pristineStream=str(original_stream),pristineStreamSha256=stream_sha,nativeBankOffset=offset,nativeBankBytes=len(sky),nativeBankSha256=sha(sky),sourceNativeSkyModel='ed85ba82',originalInGameASha256=sha(original),outputBytes=len(result),outputSha256=sha(result),originalBankAndInGamePrefixByteExact=True,gameAccepted=False)
    (output/'build-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))

def find_sky_bank(original_stream):
    with original_stream.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as data:
        for kind, offset, start, end in chunks(data):
            if kind != 0x80134000:
                continue
            models = []
            for tag, _, obj_start, obj_end in chunks(data, start, end):
                if tag != 0x80134010:
                    continue
                for field, _, header, header_end in chunks(data, obj_start, obj_end):
                    if field == 0x134011:
                        model_id = ((header + 15) & ~15) + 16
                        if model_id + 4 > header_end:
                            raise ValueError("Truncated MW model header in STREAML2RA.BUN")
                        models.append(struct.unpack_from("<I", data, model_id)[0])
            if len(models) == len(SKY_MODELS) and set(models) == SKY_MODELS:
                return offset, data[offset:end]
    raise ValueError("MW sky models are missing from TRACKS/STREAML2RA.BUN")


def padding_chunk(offset, alignment_offset=0):
    size = (alignment_offset - offset) % 128
    if 0 < size < 8:
        size += 128
    return struct.pack("<II", 0, size - 8) + bytes(size - 8) if size else b""


def combine_sky(original, offset, sky):
    if 0xB3300000 not in {kind for kind, _, start, end in chunks(original) if end > start}:
        raise ValueError("MW texture bank is missing from GLOBAL/InGameA.bun")
    # Preserve the alignment of nested model payloads when moving the solid list.
    result = original + padding_chunk(len(original), offset) + sky
    return result + padding_chunk(len(result))


def append_sky(original, original_stream):
    offset, sky = find_sky_bank(original_stream)
    return combine_sky(original, offset, sky), sky
if __name__=='__main__':main(*sys.argv[1:])
