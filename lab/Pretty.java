import java.nio.file.*;
import tools.jackson.databind.ObjectMapper;

public class Pretty {
    public static void main(String[] args) throws Exception {
        var mapper = new ObjectMapper();
        var pretty = mapper.writerWithDefaultPrettyPrinter();
        for (String name : args) {
            var obj = mapper.readTree(Files.readAllBytes(Path.of("data", name + ".json")));
            Files.write(Path.of("data", name + "jackson.json"), pretty.writeValueAsBytes(obj));
        }
    }
}
