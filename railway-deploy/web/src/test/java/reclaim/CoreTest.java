package reclaim;
import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;
import java.util.*;
class CoreTest {
 @Test void encryptRoundtrip(){String cipher=Secrets.encrypt("private answer");assertNotEquals("private answer",cipher);assertEquals("private answer",Secrets.decrypt(cipher));assertNotEquals(cipher,Secrets.encrypt("private answer"));}
 @Test void emptyDetails(){assertEquals("",Secrets.decrypt(Secrets.encrypt("")));}
 @Test void numericValidation(){assertEquals(28.61,Api.num(Map.of("latitude",28.61),"latitude",-90,90));assertThrows(Api.Failure.class,()->Api.num(Map.of("latitude",91),"latitude",-90,90));}
 @Test void inputLength(){assertThrows(Api.Failure.class,()->Api.str(Map.of("field","abc"),"field",2,true));}
 @Test void vectorDimensionGuard(){assertThrows(Api.Failure.class,()->Jobs.validate(Db.obj("model","x","text",List.of(0),"images",List.of())));}
 @Test void passwordHash(){String encoded=Auth.bcrypt.encode("password123");assertTrue(Auth.bcrypt.matches("password123",encoded));assertFalse(Auth.bcrypt.matches("wrong",encoded));}
}
