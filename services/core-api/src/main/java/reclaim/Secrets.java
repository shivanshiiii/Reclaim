package reclaim;
import java.security.*;
import java.util.*;
import java.nio.charset.StandardCharsets;
import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;
final class Secrets {
 static final SecretKeySpec KEY;
 static {try{KEY=new SecretKeySpec(MessageDigest.getInstance("SHA-256").digest(Db.env("DATA_SECRET","dev-only-data-key-change-me").getBytes(StandardCharsets.UTF_8)),"AES");}catch(Exception e){throw new IllegalStateException(e);}}
 static String encrypt(String value){if(value.isEmpty())return "";try{byte[] nonce=new byte[12];new SecureRandom().nextBytes(nonce);var c=Cipher.getInstance("AES/GCM/NoPadding");c.init(Cipher.ENCRYPT_MODE,KEY,new GCMParameterSpec(128,nonce));byte[] raw=c.doFinal(value.getBytes(StandardCharsets.UTF_8));byte[] data=new byte[nonce.length+raw.length];System.arraycopy(nonce,0,data,0,12);System.arraycopy(raw,0,data,12,raw.length);return "enc:"+Base64.getEncoder().encodeToString(data);}catch(Exception e){throw new IllegalStateException(e);}}
 static String decrypt(String value){if(value.isEmpty())return "";if(!value.startsWith("enc:"))return value;try{byte[] data=Base64.getDecoder().decode(value.substring(4));var c=Cipher.getInstance("AES/GCM/NoPadding");c.init(Cipher.DECRYPT_MODE,KEY,new GCMParameterSpec(128,Arrays.copyOf(data,12)));return new String(c.doFinal(Arrays.copyOfRange(data,12,data.length)),StandardCharsets.UTF_8);}catch(Exception e){throw new IllegalStateException("Private data cannot be decrypted",e);}}
}
