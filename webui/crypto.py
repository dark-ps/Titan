from __future__ import annotations;import hashlib;import hmac;import os;import struct;_M32=0xFFFFFFFF
def _rotl(v,n):
 return((v<<n)&_M32)|(v>>(32-n))
def _qr(s,a,b,c,d):
 s[a]=(s[a]+s[b])&_M32;s[d]=_rotl(s[d]^s[a],16);s[c]=(s[c]+s[d])&_M32;s[b]=_rotl(s[b]^s[c],12);s[a]=(s[a]+s[b])&_M32;s[d]=_rotl(s[d]^s[a],8);s[c]=(s[c]+s[d])&_M32;s[b]=_rotl(s[b]^s[c],7)
def _block(key_words,counter,nonce_words):
 init=[0x61707865,0x3320646E,0x79622D32,0x6B206574,*key_words,counter&_M32,*nonce_words];s=list(init)
 for _ in range(10):
  _qr(s,0,4,8,12);_qr(s,1,5,9,13);_qr(s,2,6,10,14);_qr(s,3,7,11,15);_qr(s,0,5,10,15);_qr(s,1,6,11,12);_qr(s,2,7,8,13);_qr(s,3,4,9,14)
 return struct.pack("<16I",*[(s[i]+init[i])&_M32 for i in range(16)])
def chacha20_xor(key:bytes,counter:int,nonce:bytes,data:bytes)->bytes:
 if len(key)!=32 or len(nonce)!=12:
  raise ValueError("bad key/nonce size")
 kw=struct.unpack("<8I",key);nw=struct.unpack("<3I",nonce);out=bytearray()
 for i in range(0,len(data),64):
  ks=_block(kw,counter+i//64,nw);chunk=data[i:i+64];out+=bytes(a^b for a,b in zip(chunk,ks))
 return bytes(out)
def poly1305(key:bytes,msg:bytes)->bytes:
 r=int.from_bytes(key[:16],"little")&0x0FFFFFFC0FFFFFFC0FFFFFFC0FFFFFFF;s=int.from_bytes(key[16:32],"little");p=(1<<130)-5;acc=0
 for i in range(0,len(msg),16):
  n=int.from_bytes(msg[i:i+16]+b"\x01","little");acc=((acc+n)*r)%p
 return((acc+s)&((1<<128)-1)).to_bytes(16,"little")
def _pad16(b:bytes)->bytes:
 return b"\x00"*((16-len(b)%16)%16)
def _mac_data(aad:bytes,ct:bytes)->bytes:
 return aad+_pad16(aad)+ct+_pad16(ct)+struct.pack("<QQ",len(aad),len(ct))
def aead_seal(key:bytes,plaintext:bytes,aad:bytes=b"")->bytes:
 nonce=os.urandom(12);return nonce+_aead_core(key,nonce,plaintext,aad)
def _aead_core(key,nonce,plaintext,aad):
 otk=chacha20_xor(key,0,nonce,b"\x00"*32);ct=chacha20_xor(key,1,nonce,plaintext);return ct+poly1305(otk,_mac_data(aad,ct))
def aead_open(key:bytes,sealed:bytes,aad:bytes=b"")->bytes:
 if len(sealed)<28:
  raise ValueError("ciphertext too short")
 nonce,body=sealed[:12],sealed[12:];ct,tag=body[:-16],body[-16:];otk=chacha20_xor(key,0,nonce,b"\x00"*32)
 if not hmac.compare_digest(poly1305(otk,_mac_data(aad,ct)),tag):
  raise ValueError("authentication failed")
 return chacha20_xor(key,1,nonce,ct)
def _stream(key:bytes,nonce:bytes,n:int)->bytes:
 out=bytearray();ctr=0
 while len(out)<n:
  out+=hashlib.blake2b(struct.pack("<Q",ctr),key=key,salt=nonce[:16],digest_size=64).digest();ctr+=1
 return bytes(out[:n])
def _sub(key:bytes,label:bytes)->bytes:
 return hmac.new(key,label,hashlib.sha256).digest()
def blob_seal(key:bytes,data:bytes,aad:bytes=b"")->bytes:
 nonce=os.urandom(16);ek,mk=_sub(key,b"enc"),_sub(key,b"mac");ks=_stream(ek,nonce,len(data));ct=(int.from_bytes(data,"big")^int.from_bytes(ks,"big")).to_bytes(len(data),"big")if data else b"";head=b"PT1"+nonce;tag=hmac.new(mk,head+aad+struct.pack("<Q",len(aad))+ct,hashlib.sha256).digest();return head+ct+tag
def blob_open(key:bytes,sealed:bytes,aad:bytes=b"")->bytes:
 if len(sealed)<3+16+32 or sealed[:3]!=b"PT1":
  raise ValueError("not a Titan blob")
 head,ct,tag=sealed[:19],sealed[19:-32],sealed[-32:];ek,mk=_sub(key,b"enc"),_sub(key,b"mac");want=hmac.new(mk,head+aad+struct.pack("<Q",len(aad))+ct,hashlib.sha256).digest()
 if not hmac.compare_digest(want,tag):
  raise ValueError("authentication failed")
 ks=_stream(ek,head[3:],len(ct));return(int.from_bytes(ct,"big")^int.from_bytes(ks,"big")).to_bytes(len(ct),"big")if ct else b""
def derive(passphrase:str,salt:bytes,n:int=2**15,r:int=8,p:int=1)->bytes:
 return hashlib.scrypt(passphrase.encode("utf-8"),salt=salt,n=n,r=r,p=p,maxmem=256*1024*1024,dklen=32)
def selftest()->bool:
 key=bytes(range(0x80,0xA0));nonce=bytes.fromhex("070000004041424344454647");aad=bytes.fromhex("50515253c0c1c2c3c4c5c6c7");pt=b"Ladies and Gentlemen of the class of '99: If I could offer you only one tip for the future, sunscreen would be it.";exp_tag=bytes.fromhex("1ae10b594f09e26a7e902ecbd0600691");sealed=_aead_core(key,nonce,pt,aad);ok=sealed[-16:]==exp_tag and sealed[:8].hex()=="d31a8d34648e60db";pk=bytes.fromhex("85d6be7857556d337f4452fe42d506a80103808afb0db2fd4abff6af4149f51b");ok=ok and poly1305(pk,b"Cryptographic Forum Research Group").hex()=="a8061dc1305136c6c22b8baf0c0127a9";rt=aead_open(key,nonce+sealed,aad);return ok and rt==pt
