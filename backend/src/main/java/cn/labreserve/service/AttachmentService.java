package cn.labreserve.service;

import cn.labreserve.common.exception.BizException;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;
import javax.imageio.*;
import javax.imageio.stream.ImageInputStream;
import java.awt.image.BufferedImage;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import static cn.labreserve.service.DeviceCatalog.invalid;

@Service
public class AttachmentService {
    private final Path root;
    public AttachmentService(@Value("${lab.upload-directory}") String directory) {
        this.root = Paths.get(directory).toAbsolutePath().normalize();
    }
    void requireUploaded(String url) {
        if (!url.matches("/uploads/[a-f0-9-]{36}\\.(png|jpg)") || !Files.isRegularFile(root.resolve(url.substring(9)))) {
            throw invalid("附件须使用已上传图片的 URL");
        }
    }
    public String save(MultipartFile file) throws IOException {
        String name = Optional.ofNullable(file.getOriginalFilename()).orElse("").toLowerCase(Locale.ROOT);
        boolean png = name.endsWith(".png");
        if (!png && !name.endsWith(".jpg") && !name.endsWith(".jpeg")) throw invalid("仅支持 PNG 和 JPEG 图片");
        if (file.isEmpty()) throw invalid("图片为空");
        if (file.getSize()>5L*1024*1024) throw new BizException(HttpStatus.PAYLOAD_TOO_LARGE,"图片不能超过 5 MB");
        BufferedImage picture;
        try (InputStream bytes=file.getInputStream(); ImageInputStream input=ImageIO.createImageInputStream(bytes)) {
            Iterator<ImageReader> readers=ImageIO.getImageReaders(input);
            if (!readers.hasNext()) throw invalid("图片内容无法识别");
            ImageReader reader=readers.next();
            try {
                reader.setInput(input);
                if (!(png ? "png" : "jpeg").equalsIgnoreCase(reader.getFormatName())) throw invalid("图片格式与后缀不一致");
                if ((long)reader.getWidth(0)*reader.getHeight(0)>16000000) throw invalid("图片不能超过 1600 万像素");
                picture=reader.read(0);
            } finally { reader.dispose(); }
        } catch (IOException ex) { throw invalid("图片损坏或无法解码"); }
        Files.createDirectories(root);
        String ext = png ? "png" : "jpg";
        String filename = UUID.randomUUID()+"."+ext;
        Path destination = root.resolve(filename);
        try (OutputStream output=Files.newOutputStream(destination,StandardOpenOption.CREATE_NEW)) {
            if (!ImageIO.write(picture,ext,output)) throw new IOException("图片保存失败");
        } catch (IOException ex) {
            Files.deleteIfExists(destination);
            throw ex;
        }
        return "/uploads/"+filename;
    }
}
