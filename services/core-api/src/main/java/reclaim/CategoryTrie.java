package reclaim;
import java.util.*;
final class CategoryTrie {
 private static final class Node {Map<Character,Node> children=new TreeMap<>();String value;}
 private final Node root=new Node();
 CategoryTrie(Collection<String> categories){for(String name:categories){Node n=root;for(char c:name.toLowerCase(Locale.ROOT).toCharArray())n=n.children.computeIfAbsent(c,k->new Node());n.value=name;}}
 List<String> prefix(String text){Node n=root;for(char c:text.toLowerCase(Locale.ROOT).toCharArray()){n=n.children.get(c);if(n==null)return List.of();}List<String> out=new ArrayList<>();collect(n,out);return out;}
 private void collect(Node n,List<String> out){if(n.value!=null)out.add(n.value);n.children.values().forEach(child->collect(child,out));}
}
